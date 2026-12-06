"""GitHub Contents API helper for committing generated assets from Cloud Run."""

from __future__ import annotations

import base64
import os
import httpx

GITHUB_API = "https://api.github.com"


async def commit_file_to_github(
    path: str,
    content_bytes: bytes,
    message: str,
    repo: str | None = None,
    branch: str = "main",
    token: str | None = None,
) -> dict:
    """Create or update a file in a GitHub repository via Contents API."""
    token = token or os.environ.get("GITHUB_TOKEN")
    repo = repo or os.environ.get("GITHUB_REPO", "manabirds/dsp-studio")
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not configured")

    url = f"{GITHUB_API}/repos/{repo}/contents/{path.lstrip('/')}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Check existing file SHA if updating
        sha = None
        get_resp = await client.get(url, headers=headers, params={"ref": branch})
        if get_resp.status_code == 200:
            sha = get_resp.json().get("sha")
        elif get_resp.status_code not in (404,):
            get_resp.raise_for_status()

        payload: dict = {
            "message": message,
            "content": base64.b64encode(content_bytes).decode("ascii"),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha

        put_resp = await client.put(url, headers=headers, json=payload)
        put_resp.raise_for_status()
        data = put_resp.json()
        return {
            "path": data["content"]["path"],
            "sha": data["content"]["sha"],
            "html_url": data["content"]["html_url"],
            "commit_sha": data["commit"]["sha"],
        }
