"""配置 API"""
import json
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, Any
from backend.database import get_db

router = APIRouter(prefix="/api/config", tags=["config"])


class ConfigUpdate(BaseModel):
    settings: dict[str, Any]


@router.get("")
async def get_config():
    """获取当前配置"""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT key, value FROM settings")
        rows = await cursor.fetchall()
        config = {}
        for row in rows:
            try:
                config[row["key"]] = json.loads(row["value"])
            except (json.JSONDecodeError, TypeError):
                config[row["key"]] = row["value"]
        return config
    finally:
        await db.close()


@router.put("")
async def update_config(req: ConfigUpdate):
    """更新配置"""
    db = await get_db()
    try:
        for key, value in req.settings.items():
            await db.execute(
                "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, datetime('now'))",
                (key, json.dumps(value) if not isinstance(value, str) else value),
            )
        await db.commit()
        return {"ok": True}
    finally:
        await db.close()
