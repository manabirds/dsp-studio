"""Cloud Run automation service for dsp-studio using Gemini API."""

from __future__ import annotations

import base64
import json
import os
import re
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from google import genai
from pydantic import BaseModel, Field

from github_sync import commit_file_to_github
from token_logger import log_usage

# デフォルトを軽量・低コストモデルへ引き下げ（高度なFAUST生成時は GEMINI_TEXT_MODEL=gemini-3.8-flash 等で上書き可）
TEXT_MODEL = os.environ.get("GEMINI_TEXT_MODEL", "gemini-3.5-flash-lite")
IMAGE_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")

app = FastAPI(title="dsp-studio Cloud Run API", version="0.1.0")


def _get_genai_client() -> genai.Client:
    return genai.Client()


def _verify_auth(authorization: str | None = Header(default=None)) -> None:
    expected = os.environ.get("API_AUTH_TOKEN")
    if not expected:
        return
    if not authorization or authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Unauthorized")


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_").lower()
    return slug or "generated_item"


# --- Schemas ---


class RecipeRequest(BaseModel):
    name: str = Field(..., description="Preset slug name, e.g. uplifting_kick_138")
    category: Literal["kicks", "bass", "plucks", "leads", "fx", "percussion"] = "kicks"
    prompt: str = Field(..., description="Sound design description")
    commit_to_github: bool = False


class OneshotRecipe(BaseModel):
    name: str
    category: Literal["kicks", "bass", "plucks", "leads", "fx", "percussion"]
    generator: Literal[
        "trance_kick",
        "trance_bass",
        "trance_pluck",
        "trance_supersaw",
        "trance_noise_sweep",
        "trance_clap",
    ]
    sample_rate: int = 44100
    bit_depth: int = 24
    params: dict[str, float]
    description: str


class FaustRequest(BaseModel):
    name: str = Field(..., description="Plugin slug name, e.g. trance_stereo_widener")
    category: Literal["synths", "effects"] = "effects"
    prompt: str = Field(..., description="DSP behavior and control parameters")
    commit_to_github: bool = False


class FaustCodeOutput(BaseModel):
    plugin_name: str
    description: str
    dsp_code: str


class UiImageRequest(BaseModel):
    name: str = Field(..., description="Asset slug name, e.g. clipper_panel_bg")
    prompt: str = Field(..., description="Visual description for VST panel, knob, or cover art")
    commit_to_github: bool = False


# --- Endpoints ---


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "dsp-studio-api"}


@app.post("/generate/recipe", dependencies=[Depends(_verify_auth)])
async def generate_recipe(req: RecipeRequest) -> dict:
    client = _get_genai_client()
    system_prompt = (
        "You are an expert Trance music DSP engineer. "
        "Convert the user's sound description into a deterministic synthesis recipe JSON "
        "compatible with dsp-studio Python generators (44.1kHz, 24-bit)."
    )
    interaction = client.interactions.create(
        model=TEXT_MODEL,
        system_instruction=system_prompt,
        input=f"Preset name: {req.name}\nCategory: {req.category}\nDesign: {req.prompt}",
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": OneshotRecipe.model_json_schema(),
        },
    )
    log_usage("dsp-studio", "generate_recipe", TEXT_MODEL, interaction, meta={"name": req.name})
    if not interaction.output_text:
        raise HTTPException(status_code=502, detail="Empty response from Gemini")

    recipe = OneshotRecipe.model_validate_json(interaction.output_text)
    result: dict = {"recipe": recipe.model_dump()}

    if req.commit_to_github:
        slug = _slugify(req.name)
        path = f"recipes/{req.category}/{slug}.json"
        payload_bytes = (json.dumps(recipe.model_dump(), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        result["github"] = await commit_file_to_github(
            path=path,
            content_bytes=payload_bytes,
            message=f"feat(recipes): add {slug} via Cloud Run",
        )
    return result


@app.post("/generate/faust", dependencies=[Depends(_verify_auth)])
async def generate_faust(req: FaustRequest) -> dict:
    client = _get_genai_client()
    system_prompt = (
        "You are an expert FAUST audio DSP programmer. "
        "Generate clean, compilable FAUST (.dsp) code using stdfaust.lib with declare metadata "
        "(name, author, version, description) and smooth UI controls (si.smoo)."
    )
    interaction = client.interactions.create(
        model=TEXT_MODEL,
        system_instruction=system_prompt,
        input=f"Plugin name: {req.name}\nCategory: {req.category}\nSpecification: {req.prompt}",
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": FaustCodeOutput.model_json_schema(),
        },
    )
    log_usage("dsp-studio", "generate_faust", TEXT_MODEL, interaction, meta={"name": req.name})
    if not interaction.output_text:
        raise HTTPException(status_code=502, detail="Empty response from Gemini")

    output = FaustCodeOutput.model_validate_json(interaction.output_text)
    result: dict = output.model_dump()

    if req.commit_to_github:
        slug = _slugify(req.name)
        path = f"dsp/{req.category}/{slug}.dsp"
        result["github"] = await commit_file_to_github(
            path=path,
            content_bytes=output.dsp_code.encode("utf-8"),
            message=f"feat(dsp): add {slug}.dsp via Cloud Run",
        )
    return result


@app.post("/generate/ui-image", dependencies=[Depends(_verify_auth)])
async def generate_ui_image(req: UiImageRequest) -> dict:
    client = _get_genai_client()
    interaction = client.interactions.create(
        model=IMAGE_MODEL,
        input=req.prompt,
    )
    log_usage("dsp-studio", "generate_ui_image", IMAGE_MODEL, interaction, image_count=1, meta={"name": req.name})
    if not interaction.output_image or not interaction.output_image.data:
        raise HTTPException(status_code=502, detail="No image returned from Gemini")

    image_b64 = interaction.output_image.data
    mime_type = getattr(interaction.output_image, "mime_type", "image/png") or "image/png"
    result: dict = {
        "name": _slugify(req.name),
        "mime_type": mime_type,
        "image_base64": image_b64,
    }

    if req.commit_to_github:
        slug = _slugify(req.name)
        ext = "jpg" if "jpeg" in mime_type else "png"
        path = f"ui/{slug}.{ext}"
        result["github"] = await commit_file_to_github(
            path=path,
            content_bytes=base64.b64decode(image_b64),
            message=f"feat(ui): add {slug}.{ext} via Cloud Run",
        )
    return result
