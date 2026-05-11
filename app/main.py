from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api import api_router
from app.config import settings
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    import app.models  # noqa: F401 — 注册 ORM 表到 metadata

    init_db()

    # 启动定时任务调度器
    from app.services.scheduler import start_scheduler
    start_scheduler()

    yield

    # 关闭时
    from app.services.scheduler import stop_scheduler
    stop_scheduler()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(api_router)

# 托管静态文件
import os
static_path = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/")
def root() -> dict:
    return FileResponse("static/index.html")


@app.get("/docs")
def docs() -> dict:
    return {"message": "API 文档", "url": "/docs"}