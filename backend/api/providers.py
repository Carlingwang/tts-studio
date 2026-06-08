"""Provider 管理 API"""
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from backend.database import get_db
from backend.providers.mimo import MiMoProvider, MIMO_VOICES
from backend.providers.edge_tts import EDGE_VOICES

router = APIRouter(prefix="/api/providers", tags=["providers"])


class ProviderCreate(BaseModel):
    name: str
    type: str = "custom"
    endpoint: str
    api_key: Optional[str] = None
    models: list[str] = []
    is_default: bool = False


class ProviderUpdate(BaseModel):
    name: Optional[str] = None
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    models: Optional[list[str]] = None
    is_default: Optional[bool] = None


class ProviderResponse(BaseModel):
    id: str
    name: str
    type: str
    endpoint: str
    api_key_set: bool
    models: list[str]
    voices: list[dict]
    is_default: bool


async def _get_provider_dict(row) -> dict:
    """Convert DB row to response dict"""
    config = json.loads(row["config"]) if row["config"] else {}
    models = config.get("models", [])
    if row["type"] == "mimo" and not models:
        models = ["mimo-v2-tts", "mimo-v2.5-tts", "mimo-v2.5-tts-voicedesign", "mimo-v2.5-tts-voiceclone"]

    # Get voices from DB
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT voice_id, display_name, language, gender FROM voices WHERE provider_id = ?",
            (row["id"],)
        )
        voice_rows = await cursor.fetchall()
        voices = [
            {"id": v["voice_id"], "name": v["display_name"], "lang": v["language"], "gender": v["gender"]}
            for v in voice_rows
        ]
    finally:
        await db.close()

    # Fallback: hardcoded voices for built-in providers
    if not voices:
        if row["type"] == "mimo":
            for model_voices in MIMO_VOICES.values():
                voices.extend(model_voices)
            seen = set()
            unique = []
            for v in voices:
                if v["id"] not in seen:
                    seen.add(v["id"])
                    unique.append(v)
            voices = unique
        elif row["type"] == "edge":
            voices = [{"id": v["id"], "name": v["name"], "lang": v["lang"], "gender": v["gender"]} for v in EDGE_VOICES]

    return {
        "id": row["id"],
        "name": row["name"],
        "type": row["type"],
        "endpoint": row["base_url"] or "",
        "api_key_set": bool(row["api_key"]),
        "models": models,
        "voices": voices,
        "is_default": config.get("is_default", row["id"] == "mimo"),
    }


@router.get("", response_model=list[ProviderResponse])
async def list_providers():
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM providers WHERE is_active = 1 ORDER BY created_at")
        rows = await cursor.fetchall()
        result = []
        for row in rows:
            result.append(await _get_provider_dict(row))
        return result
    finally:
        await db.close()


@router.post("", response_model=ProviderResponse)
async def create_provider(req: ProviderCreate):
    import uuid
    provider_id = str(uuid.uuid4())[:8]
    config = json.dumps({"models": req.models, "is_default": req.is_default})

    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO providers (id, name, type, base_url, api_key, config) VALUES (?, ?, ?, ?, ?, ?)",
            (provider_id, req.name, req.type, req.endpoint, req.api_key, config),
        )
        await db.commit()

        cursor = await db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
        row = await cursor.fetchone()
        return await _get_provider_dict(row)
    finally:
        await db.close()


@router.put("/{provider_id}", response_model=ProviderResponse)
async def update_provider(provider_id: str, req: ProviderUpdate):
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
        row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Provider not found: {provider_id}")

        config = json.loads(row["config"]) if row["config"] else {}
        if req.models is not None:
            config["models"] = req.models
        if req.is_default is not None:
            config["is_default"] = req.is_default

        await db.execute(
            "UPDATE providers SET name = ?, base_url = ?, api_key = COALESCE(?, api_key), config = ? WHERE id = ?",
            (req.name or row["name"], req.endpoint or row["base_url"], req.api_key, json.dumps(config), provider_id),
        )
        await db.commit()

        cursor = await db.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
        row = await cursor.fetchone()
        return await _get_provider_dict(row)
    finally:
        await db.close()


@router.delete("/{provider_id}")
async def delete_provider(provider_id: str):
    if provider_id == "mimo":
        raise HTTPException(status_code=400, detail="Cannot delete default MiMo provider")

    db = await get_db()
    try:
        cursor = await db.execute("SELECT id FROM providers WHERE id = ?", (provider_id,))
        if not await cursor.fetchone():
            raise HTTPException(status_code=404, detail=f"Provider not found: {provider_id}")

        await db.execute("DELETE FROM providers WHERE id = ?", (provider_id,))
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()
