"""
对话 API - 核心功能
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Character, Event, Conversation
from app.services.qwen import qwen_service
from app.services.prompt import prompt_service
from app.services.retrieval import retrieval_service
from app.config import settings

router = APIRouter(prefix="/chat", tags=["对话"])


class ChatRequest(BaseModel):
    character_id: int
    message: str
    temperature: Optional[float] = 0.7


class ChatResponse(BaseModel):
    reply: str
    character_name: str


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """
    发送消息，获取角色回复

    核心流程：
    1. 加载角色设定
    2. 获取当天事件
    3. 检索相关历史事件
    4. 获取对话历史
    5. 构造 Prompt 并调用 AI
    6. 保存对话历史
    """
    # 1. 获取角色
    character = db.query(Character).filter(Character.id == request.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    # 2. 获取今天的事件
    today = date.today()
    today_events = (
        db.query(Event)
        .filter(Event.character_id == request.character_id, Event.date == today)
        .all()
    )

    # 3. 检索相关历史事件（语义搜索）
    related_events = retrieval_service.search(
        query=request.message,
        character_id=request.character_id,
        n_results=3,
    )
    related_event_texts = [e["event_text"] for e in related_events]

    # 4. 获取对话历史
    conversation_history = (
        db.query(Conversation)
        .filter(Conversation.character_id == request.character_id)
        .order_by(Conversation.created_at.desc())
        .limit(settings.conversation_history_rounds * 2)
        .all()
    )
    conversation_history = list(reversed(conversation_history))

    # 5. 保存用户消息
    user_conv = Conversation(
        character_id=request.character_id,
        role="user",
        content=request.message,
    )
    db.add(user_conv)

    # 6. 构造 Prompt 并调用 AI
    try:
        messages = prompt_service.build_chat_messages(
            character=character,
            user_message=request.message,
            today_events=today_events,
            related_events=related_event_texts,
            conversation_history=conversation_history,
        )

        reply = qwen_service.chat(
            messages=messages,
            temperature=request.temperature,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成回复失败: {str(e)}")

    # 7. 保存 AI 回复
    assistant_conv = Conversation(
        character_id=request.character_id,
        role="assistant",
        content=reply,
    )
    db.add(assistant_conv)
    db.commit()

    return ChatResponse(reply=reply, character_name=character.name)


@router.get("/history")
def get_chat_history(
    character_id: int = Query(..., description="角色 ID"),
    limit: int = Query(20, description="返回消息数量"),
    db: Session = Depends(get_db),
):
    """获取对话历史"""
    conversations = (
        db.query(Conversation)
        .filter(Conversation.character_id == character_id)
        .order_by(Conversation.created_at.desc())
        .limit(limit)
        .all()
    )

    conversations = list(reversed(conversations))

    return [
        {
            "id": conv.id,
            "character_id": conv.character_id,
            "role": conv.role,
            "content": conv.content,
            "created_at": conv.created_at.isoformat(),
        }
        for conv in conversations
    ]


@router.delete("/history")
def clear_chat_history(character_id: int = Query(..., description="角色 ID"), db: Session = Depends(get_db)):
    """清空对话历史"""
    db.query(Conversation).filter(Conversation.character_id == character_id).delete()
    db.commit()
    return {"message": "对话历史已清空"}