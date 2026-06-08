"""TTS Studio 配置管理"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件（项目根目录）
ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    """应用配置（从环境变量读取）"""

    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    APP_SECRET_KEY: str = os.getenv("APP_SECRET_KEY", "")

    # MiMo TTS
    MIMO_API_KEY: str = os.getenv("MIMO_API_KEY", "")
    MIMO_BASE_URL: str = os.getenv("MIMO_BASE_URL", "")
    MIMO_MODEL: str = os.getenv("MIMO_MODEL", "mimo-v2.5-tts")
    MIMO_VOICE: str = os.getenv("MIMO_VOICE", "苏打")

    # 数据库
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///data/tts_studio.db")

    # 目录
    OUTPUT_DIR: Path = ROOT_DIR / os.getenv("OUTPUT_DIR", "data/outputs")
    UPLOAD_DIR: Path = ROOT_DIR / os.getenv("UPLOAD_DIR", "data/uploads")
    CACHE_DIR: Path = ROOT_DIR / os.getenv("CACHE_DIR", "data/cache")

    def __init__(self):
        # 确保目录存在
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    @property
    def db_path(self) -> Path:
        """SQLite 数据库文件路径"""
        url = self.DATABASE_URL
        if url.startswith("sqlite:///"):
            return ROOT_DIR / url.replace("sqlite:///", "")
        return ROOT_DIR / "data" / "tts_studio.db"


settings = Settings()
