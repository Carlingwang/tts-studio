"""TTS Studio - FastAPI 入口"""
import uvicorn
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.task_manager import TaskManager
from backend.api.tasks import router as tasks_router, set_task_manager
from backend.api.providers import router as providers_router
from backend.api.voices import router as voices_router
from backend.api.preview import router as preview_router
from backend.api.config import router as config_router
from backend.api.files import router as files_router
from backend.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    tm = TaskManager()
    await tm.start()
    set_task_manager(tm)
    print(f"[TTS Studio] 启动完成 - http://{settings.APP_HOST}:{settings.APP_PORT}")
    yield
    # 关闭
    await tm.stop()
    print("[TTS Studio] 已关闭")


app = FastAPI(
    title="TTS Studio",
    description="长文本 TTS 合成平台",
    version="0.2.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(tasks_router)
app.include_router(providers_router)
app.include_router(voices_router)
app.include_router(preview_router)
app.include_router(config_router)
app.include_router(files_router)


@app.get("/api")
async def api_info():
    return {
        "name": "TTS Studio",
        "version": "0.2.0",
        "status": "running",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


# 生产模式：FastAPI 直接 serve 前端 build
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=True,
    )
