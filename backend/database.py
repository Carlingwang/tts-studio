"""SQLite 数据库连接 + schema + 迁移"""
import aiosqlite
from pathlib import Path
from backend.config import settings

# Schema SQL（来自设计规格书 v1.3）
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT DEFAULT (datetime('now')),
    description TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS providers (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    type        TEXT NOT NULL CHECK (type IN ('mimo','openai','edge','elevenlabs','custom')),
    base_url    TEXT,
    api_key     TEXT,
    config      TEXT DEFAULT '{}',
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id               TEXT PRIMARY KEY,
    provider_id      TEXT REFERENCES providers(id),
    model            TEXT,
    voice            TEXT,
    input_text       TEXT,
    input_type       TEXT CHECK (input_type IN ('text','markdown','pdf','docx','pptx','xlsx','html','csv','json','xml','epub')),
    input_file_path  TEXT,
    style_config     TEXT DEFAULT '{}',
    status           TEXT DEFAULT 'pending'
                     CHECK (status IN ('pending','processing','completed','failed','cancelled')),
    total_chunks     INTEGER DEFAULT 0,
    completed_chunks INTEGER DEFAULT 0,
    failed_chunks    INTEGER DEFAULT 0,
    output_path      TEXT,
    output_format    TEXT DEFAULT 'wav'
                     CHECK (output_format IN ('wav','mp3','ogg','flac')),
    duration_seconds REAL,
    file_size_bytes  INTEGER,
    error_log        TEXT,
    created_at       TEXT DEFAULT (datetime('now')),
    updated_at       TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chunks (
    id               TEXT PRIMARY KEY,
    task_id          TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    chunk_index      INTEGER NOT NULL,
    text_content     TEXT NOT NULL,
    style_override   TEXT,
    audio_path       TEXT,
    duration_seconds REAL,
    status           TEXT DEFAULT 'pending'
                     CHECK (status IN ('pending','processing','completed','failed','cancelled')),
    retry_count      INTEGER DEFAULT 0,
    error_message    TEXT,
    created_at       TEXT DEFAULT (datetime('now')),
    updated_at       TEXT DEFAULT (datetime('now')),
    UNIQUE (task_id, chunk_index)
);

CREATE TABLE IF NOT EXISTS voices (
    id           TEXT PRIMARY KEY,
    provider_id  TEXT NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    voice_id     TEXT NOT NULL,
    display_name TEXT,
    language     TEXT,
    gender       TEXT,
    preview_path TEXT,
    is_favorite  INTEGER DEFAULT 0,
    metadata     TEXT DEFAULT '{}',
    created_at   TEXT DEFAULT (datetime('now')),
    UNIQUE (provider_id, voice_id)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_chunks_task ON chunks(task_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_chunks_status ON chunks(status) WHERE status IN ('pending','processing');
CREATE INDEX IF NOT EXISTS idx_voices_provider ON voices(provider_id);
CREATE INDEX IF NOT EXISTS idx_voices_favorites ON voices(is_favorite) WHERE is_favorite = 1;
"""

# Trigger SQL（单独执行，IF NOT EXISTS 不适用于 trigger）
TRIGGER_SQL = """
CREATE TRIGGER IF NOT EXISTS chunks_updated_at AFTER UPDATE ON chunks
BEGIN UPDATE chunks SET updated_at = datetime('now') WHERE id = NEW.id; END;
"""


async def get_db() -> aiosqlite.Connection:
    """获取数据库连接"""
    db_path = settings.db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(str(db_path))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db(db: aiosqlite.Connection):
    """初始化数据库 schema"""
    await db.executescript(SCHEMA_SQL)
    try:
        await db.executescript(TRIGGER_SQL)
    except Exception:
        pass  # trigger 已存在

    # 插入默认 MiMo Provider（如果不存在，API Key 需用户在设置页配置）
    from backend.config import settings
    base_url = settings.MIMO_BASE_URL or "https://token-plan-sgp.xiaomimimo.com/v1"
    await db.execute(
        """INSERT OR IGNORE INTO providers (id, name, type, base_url, api_key, config)
        VALUES ('mimo', 'MiMo TTS', 'mimo', ?, '',
                '{"default_model": "mimo-v2.5-tts", "default_voice": "苏打", "models": ["mimo-v2-tts", "mimo-v2.5-tts", "mimo-v2.5-tts-voicedesign", "mimo-v2.5-tts-voiceclone"], "is_default": false}')""",
        (base_url,),
    )

    # 插入 Edge TTS Provider（免费，默认 Provider）
    await db.execute(
        """INSERT OR IGNORE INTO providers (id, name, type, base_url, api_key, config)
        VALUES ('edge', 'Edge TTS（免费）', 'edge', '', '',
                '{"default_model": "edge-tts", "default_voice": "zh-CN-YunxiNeural", "models": ["edge-tts"], "is_default": true}')""",
    )

    # 插入默认 schema version
    await db.execute("""
        INSERT OR IGNORE INTO schema_version (version, description)
        VALUES (1, 'initial schema')
    """)

    await db.commit()


async def recover_on_startup(db: aiosqlite.Connection):
    """服务器重启后恢复任务状态"""
    await db.execute("""
        UPDATE tasks SET status = 'pending', updated_at = datetime('now')
        WHERE status = 'processing'
    """)
    await db.execute("""
        UPDATE chunks SET status = 'pending', updated_at = datetime('now')
        WHERE status = 'processing'
    """)
    await db.commit()
