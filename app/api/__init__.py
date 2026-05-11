from fastapi import APIRouter

from app.api import health, character, event, chat, import_wechat

api_router = APIRouter()

# 健康检查
api_router.include_router(health.router, tags=["health"])

# 角色管理
api_router.include_router(character.router)

# 事件管理
api_router.include_router(event.router)

# 对话
api_router.include_router(chat.router)

# 数据导入
api_router.include_router(import_wechat.router)