"""
事件管理 API
"""
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Character, Event
from app.services.qwen import qwen_service
from app.services.retrieval import retrieval_service

router = APIRouter(prefix="/events", tags=["事件管理"])


class EventCreate(BaseModel):
    character_id: int
    event_text: str
    mood: Optional[str] = None


class EventUpdate(BaseModel):
    event_text: Optional[str] = None
    mood: Optional[str] = None


class EventResponse(BaseModel):
    id: int
    character_id: int
    date: date
    event_text: str
    mood: Optional[str] = None
    embedding_id: Optional[str] = None

    class Config:
        from_attributes = True


class GenerateEventsRequest(BaseModel):
    character_id: int
    date: Optional[date] = None


class RegenerateEventsRequest(BaseModel):
    """重新生成事件的请求"""
    character_id: int
    date: date
    hint: Optional[str] = None  # 可选的提示词，比如"今天心情不好"、"今天和闺蜜逛街了"


@router.get("", response_model=List[EventResponse])
def list_events(
    character_id: int = Query(..., description="角色 ID"),
    event_date: Optional[date] = Query(None, alias="date", description="事件日期"),
    limit: int = Query(20, description="返回数量"),
    db: Session = Depends(get_db),
):
    """获取角色的事件列表"""
    query = db.query(Event).filter(Event.character_id == character_id)

    if event_date:
        query = query.filter(Event.date == event_date)

    events = query.order_by(Event.date.desc()).limit(limit).all()
    return events


@router.post("", response_model=EventResponse)
def create_event(event: EventCreate, db: Session = Depends(get_db)):
    """添加事件"""
    character = db.query(Character).filter(Character.id == event.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    db_event = Event(
        character_id=event.character_id,
        date=date.today(),
        event_text=event.event_text,
        mood=event.mood,
    )
    db.add(db_event)
    db.commit()
    db.refresh(db_event)

    try:
        embedding_id = retrieval_service.add_event(
            character_id=event.character_id,
            event_text=event.event_text,
            metadata={"mood": event.mood, "date": str(db_event.date)},
        )
        db_event.embedding_id = embedding_id
        db.commit()
    except Exception as e:
        print(f"向量存储失败: {e}")

    return db_event


@router.post("/generate", response_model=List[EventResponse])
def generate_events(request: GenerateEventsRequest, db: Session = Depends(get_db)):
    """让 AI 自动生成今天的事件"""
    character = db.query(Character).filter(Character.id == request.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    event_date = request.date or date.today()

    existing = (
        db.query(Event)
        .filter(Event.character_id == request.character_id, Event.date == event_date)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="今天已生成事件，请先删除现有事件")

    try:
        events_data = qwen_service.generate_events(
            character_personality=character.personality,
            character_background=character.background or "",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成事件失败: {str(e)}")

    if not events_data:
        raise HTTPException(status_code=500, detail="未能生成有效事件")

    created_events = []
    for event_data in events_data:
        db_event = Event(
            character_id=request.character_id,
            date=event_date,
            event_text=event_data.get("event", ""),
            mood=event_data.get("mood"),
        )
        db.add(db_event)
        db.flush()

        try:
            embedding_id = retrieval_service.add_event(
                character_id=request.character_id,
                event_text=event_data.get("event", ""),
                metadata={"mood": event_data.get("mood"), "date": str(event_date)},
            )
            db_event.embedding_id = embedding_id
        except Exception as e:
            print(f"向量存储失败: {e}")

        created_events.append(db_event)

    db.commit()
    for event in created_events:
        db.refresh(event)

    return created_events


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, db: Session = Depends(get_db)):
    """获取事件详情"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")
    return event


@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: int, event: EventUpdate, db: Session = Depends(get_db)):
    """更新事件"""
    db_event = db.query(Event).filter(Event.id == event_id).first()
    if not db_event:
        raise HTTPException(status_code=404, detail="事件不存在")

    for key, value in event.model_dump(exclude_unset=True).items():
        setattr(db_event, key, value)

    db.commit()
    db.refresh(db_event)
    return db_event


@router.delete("/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db)):
    """删除事件"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="事件不存在")

    db.delete(event)
    db.commit()
    return {"message": "事件已删除"}


@router.post("/preset/xiaohong-today")
def create_xiaohong_today_events(db: Session = Depends(get_db)):
    """为小红创建今天的预设事件"""
    character = db.query(Character).filter(Character.name == "小红").first()
    if not character:
        raise HTTPException(status_code=404, detail="请先创建小红角色")

    today = date.today()

    existing = (
        db.query(Event)
        .filter(Event.character_id == character.id, Event.date == today)
        .first()
    )
    if existing:
        return {"message": "今天已有事件", "events": [existing]}

    preset_events = [
        {"event_text": "早上 9 点起床，化了个美美的妆出门", "mood": "开心"},
        {"event_text": "中午和同事去新开的餐厅吃饭，点了一份沙拉", "mood": "满足"},
        {"event_text": "下午开会讨论新项目，头脑风暴想了很多创意", "mood": "兴奋"},
        {"event_text": "下班后去健身房上了一节瑜伽课，舒服多了", "mood": "放松"},
    ]

    created_events = []
    for event_data in preset_events:
        db_event = Event(
            character_id=character.id,
            date=today,
            event_text=event_data["event_text"],
            mood=event_data["mood"],
        )
        db.add(db_event)
        db.flush()

        try:
            embedding_id = retrieval_service.add_event(
                character_id=character.id,
                event_text=event_data["event_text"],
                metadata={"mood": event_data["mood"], "date": str(today)},
            )
            db_event.embedding_id = embedding_id
        except Exception as e:
            print(f"向量存储失败: {e}")

        created_events.append(db_event)

    db.commit()
    for event in created_events:
        db.refresh(event)

    return {"message": "事件创建成功", "events": created_events}


@router.post("/generate-all", tags=["定时任务"])
def generate_events_for_all():
    """
    手动触发为所有角色生成今日事件
    相当于定时任务的立即执行
    """
    from app.services.scheduler import trigger_event_generation

    result = trigger_event_generation()
    return result


@router.post("/generate/{character_id}", response_model=List[EventResponse], tags=["定时任务"])
def generate_events_for_character(character_id: int, db: Session = Depends(get_db)):
    """
    手动触发为指定角色生成今日事件

    Args:
        character_id: 角色 ID
    """
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    from app.services.scheduler import generate_events_for_character as gen_events

    today = date.today()

    # 检查今天是否已有事件
    existing = db.query(Event).filter(
        Event.character_id == character_id,
        Event.date == today
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="今天已有事件，请先删除现有事件")

    # 生成事件
    gen_events(character, db)

    # 返回生成的事件
    events = db.query(Event).filter(
        Event.character_id == character_id,
        Event.date == today
    ).all()

    return events


@router.post("/regenerate", response_model=List[EventResponse], tags=["事件管理"])
def regenerate_events(request: RegenerateEventsRequest, db: Session = Depends(get_db)):
    """
    重新生成某一天的事件（会删除旧事件，生成新的）

    - 可以不传 hint，纯重新生成
    - 也可以传 hint，比如"今天心情不好"、"今天和闺蜜逛街了"
    - hint 会引导生成更符合实际情况的事件
    """
    character = db.query(Character).filter(Character.id == request.character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    # 删除旧事件
    old_events = db.query(Event).filter(
        Event.character_id == request.character_id,
        Event.date == request.date
    ).all()

    for event in old_events:
        db.delete(event)

    db.commit()

    # 调用 AI 重新生成事件
    events_data = qwen_service.generate_events_with_hint(
        character_personality=character.personality,
        character_background=character.background or "",
        hint=request.hint,
    )

    if not events_data:
        raise HTTPException(status_code=500, detail="生成事件失败")

    # 保存新事件
    created_events = []
    for event_data in events_data:
        event_text = event_data.get("event", "").strip()
        if not event_text:
            continue

        db_event = Event(
            character_id=request.character_id,
            date=request.date,
            event_text=event_text,
            mood=event_data.get("mood"),
        )
        db.add(db_event)
        db.flush()

        # 添加到向量数据库
        try:
            embedding_id = retrieval_service.add_event(
                character_id=request.character_id,
                event_text=event_text,
                metadata={"mood": event_data.get("mood"), "date": str(request.date)},
            )
            db_event.embedding_id = embedding_id
        except Exception as e:
            print(f"向量存储失败: {e}")

        created_events.append(db_event)

    db.commit()
    for event in created_events:
        db.refresh(event)

    return created_events