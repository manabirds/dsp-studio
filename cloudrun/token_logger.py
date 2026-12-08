"""Shared Gemini API token usage & JPY cost logger for Python scripts and Cloud Run Jobs.

Outputs structured single-line JSON to stdout (auto-parsed by Cloud Logging) and,
when running locally (or when TOKEN_LOG_FILE is set), appends to a local JSONL log.

CLI summary example:
    python shared/token_logger.py --days 7
"""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

JST = timezone(timedelta(hours=9))
DEFAULT_USD_TO_JPY = float(os.getenv("TOKEN_LOG_USD_JPY", "155.0"))

# Pricing as of 2026-12 (USD per 1M tokens, plus per-image output estimate for image models).
# Note: gemini-3.8-flash promotional rate ($0.75/$3.75) ends 2026-12-31; from 2027-01-01 it is $1.50/$7.50.
MODEL_PRICING_USD: dict[str, dict[str, float]] = {
    "gemini-3.5-flash-lite": {
        "input_per_1m": 0.30,
        "output_per_1m": 2.50,
        "cached_per_1m": 0.03,
    },
    "gemini-3.1-flash-lite": {
        "input_per_1m": 0.25,
        "output_per_1m": 1.50,
        "cached_per_1m": 0.025,
    },
    "gemini-3.8-flash": {
        "input_per_1m": 0.75,
        "output_per_1m": 3.75,
        "cached_per_1m": 0.075,
    },
    "gemini-4-hydrogen": {
        "input_per_1m": 1.50,
        "output_per_1m": 7.50,
        "cached_per_1m": 0.15,
    },
    "gemini-nano-banana-2.1": {
        "input_per_1m": 1.50,
        "output_per_1m": 10.00,
        "image_output_per_1m": 30.00,
        "per_image_1k": 0.0336,
    },
    "gemini-3.1-flash-lite-image": {
        "input_per_1m": 0.25,
        "output_per_1m": 1.50,
        "image_output_per_1m": 30.00,
        "per_image_1k": 0.034,
    },
    "gemini-3-pro-image": {
        "input_per_1m": 2.00,
        "output_per_1m": 12.00,
        "image_output_per_1m": 120.00,
        "per_image_1k": 0.134,
    },
}


def _lookup_pricing(model: str) -> dict[str, float]:
    norm = (model or "").lower().removeprefix("models/")
    if norm in MODEL_PRICING_USD:
        return MODEL_PRICING_USD[norm]
    for key, val in MODEL_PRICING_USD.items():
        if norm.startswith(key):
            return val
    # Fallback to 3.5-flash-lite rates
    return MODEL_PRICING_USD["gemini-3.5-flash-lite"]


def estimate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    thoughts_tokens: int = 0,
    cached_tokens: int = 0,
    image_count: int = 0,
) -> float:
    """Estimate USD cost for a single Gemini API call."""
    p = _lookup_pricing(model)
    billable_input = max(0, input_tokens - cached_tokens)
    input_cost = (billable_input / 1_000_000) * p.get("input_per_1m", 0.30)
    cached_cost = (cached_tokens / 1_000_000) * p.get("cached_per_1m", p.get("input_per_1m", 0.30) * 0.1)

    if image_count > 0 and "per_image_1k" in p:
        # Image generation models bill output image tokens separately from text/thinking tokens.
        image_cost = image_count * p["per_image_1k"]
        text_out_cost = (thoughts_tokens / 1_000_000) * p.get("output_per_1m", 10.0)
        return input_cost + cached_cost + image_cost + text_out_cost

    total_out = output_tokens + thoughts_tokens
    output_cost = (total_out / 1_000_000) * p.get("output_per_1m", 2.50)
    return input_cost + cached_cost + output_cost


def _extract_usage(response: Any) -> dict[str, int]:
    """Extract token counts from generate_content or interactions.create responses."""
    usage = getattr(response, "usage_metadata", None) or getattr(response, "usage", None)
    if usage is None and isinstance(response, dict):
        usage = response.get("usageMetadata") or response.get("usage")
    if not usage:
        return {
            "input_tokens": 0,
            "output_tokens": 0,
            "thoughts_tokens": 0,
            "cached_tokens": 0,
            "total_tokens": 0,
        }

    def _get(*names: str) -> int:
        for name in names:
            val = usage.get(name) if isinstance(usage, dict) else getattr(usage, name, None)
            if val is not None:
                try:
                    return int(val)
                except (TypeError, ValueError):
                    pass
        return 0

    input_tokens = _get("prompt_token_count", "promptTokenCount", "total_input_tokens", "input_tokens")
    output_tokens = _get("candidates_token_count", "candidatesTokenCount", "total_output_tokens", "output_tokens")
    thoughts_tokens = _get("thoughts_token_count", "thoughtsTokenCount", "total_thought_tokens", "thought_tokens")
    cached_tokens = _get("cached_content_token_count", "cachedContentTokenCount", "total_cached_tokens", "cached_tokens")
    total_tokens = _get("total_token_count", "totalTokenCount", "total_tokens")
    if total_tokens == 0:
        total_tokens = input_tokens + output_tokens + thoughts_tokens
    elif thoughts_tokens == 0 and total_tokens > (input_tokens + output_tokens):
        # Some SDK responses omit thoughts_token_count but include it in total_token_count.
        thoughts_tokens = max(0, total_tokens - input_tokens - output_tokens)

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "thoughts_tokens": thoughts_tokens,
        "cached_tokens": cached_tokens,
        "total_tokens": total_tokens,
    }


def _resolve_log_path(log_path: str | Path | None) -> Path | None:
    if log_path is not None:
        return Path(log_path)
    env_path = os.getenv("TOKEN_LOG_FILE", "").strip()
    if env_path:
        return Path(env_path)
    # In Cloud Run, stdout structured JSON is collected by Cloud Logging automatically.
    if os.getenv("CLOUD_RUN_JOB") or os.getenv("K_SERVICE"):
        return None
    # Locally, write under bird/logs/token_usage.jsonl if inside the bird workspace.
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").exists() and (parent / "shared").exists():
            return parent / "logs" / "token_usage.jsonl"
    return Path(__file__).resolve().parent / "token_usage.jsonl"


def log_usage(
    app: str,
    task: str,
    model: str,
    response: Any,
    *,
    meta: dict[str, Any] | None = None,
    image_count: int = 0,
    log_path: str | Path | None = None,
) -> dict[str, Any]:
    """Emit structured token & cost JSON log and optionally append to local JSONL."""
    counts = _extract_usage(response)
    usd = estimate_cost_usd(
        model=model,
        input_tokens=counts["input_tokens"],
        output_tokens=counts["output_tokens"],
        thoughts_tokens=counts["thoughts_tokens"],
        cached_tokens=counts["cached_tokens"],
        image_count=image_count,
    )
    jpy = usd * DEFAULT_USD_TO_JPY

    record: dict[str, Any] = {
        "event": "gemini_token_usage",
        "timestamp": datetime.now(JST).isoformat(timespec="seconds"),
        "app": app,
        "task": task,
        "model": model,
        **counts,
        "image_count": image_count,
        "est_cost_usd": round(usd, 6),
        "est_cost_jpy": round(jpy, 4),
    }
    if meta:
        record["meta"] = meta

    print(json.dumps(record, ensure_ascii=False))

    target = _resolve_log_path(log_path)
    if target is not None:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            pass
    return record


def print_summary(log_file: Path, days: int = 7) -> None:
    """Aggregate local JSONL token usage logs by app and model."""
    if not log_file.exists():
        print(f"No token log found at: {log_file}")
        return
    cutoff = datetime.now(JST) - timedelta(days=days)
    buckets: dict[tuple[str, str, str], dict[str, float]] = defaultdict(
        lambda: {"calls": 0, "in": 0, "out": 0, "thoughts": 0, "total": 0, "jpy": 0.0}
    )
    for line in log_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            ts = datetime.fromisoformat(rec["timestamp"])
        except Exception:
            continue
        if ts < cutoff:
            continue
        key = (rec.get("app", "?"), rec.get("task", "?"), rec.get("model", "?"))
        b = buckets[key]
        b["calls"] += 1
        b["in"] += rec.get("input_tokens", 0)
        b["out"] += rec.get("output_tokens", 0)
        b["thoughts"] += rec.get("thoughts_tokens", 0)
        b["total"] += rec.get("total_tokens", 0)
        b["jpy"] += float(rec.get("est_cost_jpy", 0.0))

    if not buckets:
        print(f"No entries within last {days} day(s) in {log_file}")
        return

    print(f"=== Gemini Token Usage Summary (last {days} days) ===")
    print(f"{'App / Task':<32} {'Model':<26} {'Calls':>6} {'Input':>9} {'Out+Thk':>9} {'Est JPY':>9}")
    print("-" * 97)
    grand_jpy = 0.0
    for (app, task, model), b in sorted(buckets.items(), key=lambda kv: kv[1]["jpy"], reverse=True):
        out_thk = int(b["out"] + b["thoughts"])
        grand_jpy += b["jpy"]
        print(
            f"{app + '/' + task:<32} {model:<26} {int(b['calls']):>6} "
            f"{int(b['in']):>9,} {out_thk:>9,} {b['jpy']:>8.2f}円"
        )
    print("-" * 97)
    print(f"{'TOTAL':<86} {grand_jpy:>8.2f}円")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Summarize Gemini token usage JSONL logs.")
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7)")
    parser.add_argument("--file", type=str, default="", help="Path to token_usage.jsonl")
    args = parser.parse_args()
    path = Path(args.file) if args.file else _resolve_log_path(None)
    if path is None:
        raise SystemExit("Specify --file when running outside a local workspace.")
    print_summary(path, days=args.days)
