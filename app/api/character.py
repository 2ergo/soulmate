"""
角色管理 API
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Character
from app.services.retrieval import retrieval_service

router = APIRouter(prefix="/characters", tags=["角色管理"])


class CharacterCreate(BaseModel):
    name: str
    personality: str
    rules: Optional[str] = None
    speech_habits: Optional[str] = None
    background: Optional[str] = None
    avatar_url: Optional[str] = None


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    personality: Optional[str] = None
    rules: Optional[str] = None
    speech_habits: Optional[str] = None
    background: Optional[str] = None
    avatar_url: Optional[str] = None


class CharacterResponse(BaseModel):
    id: int
    name: str
    personality: str
    rules: Optional[str] = None
    speech_habits: Optional[str] = None
    background: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


@router.get("", response_model=List[CharacterResponse])
def list_characters(db: Session = Depends(get_db)):
    """获取所有角色列表"""
    characters = db.query(Character).order_by(Character.created_at.desc()).all()
    return characters


@router.post("", response_model=CharacterResponse)
def create_character(character: CharacterCreate, db: Session = Depends(get_db)):
    """创建新角色"""
    db_character = Character(**character.model_dump())
    db.add(db_character)
    db.commit()
    db.refresh(db_character)
    return db_character


@router.get("/{character_id}", response_model=CharacterResponse)
def get_character(character_id: int, db: Session = Depends(get_db)):
    """获取角色详情"""
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    return character


@router.put("/{character_id}", response_model=CharacterResponse)
def update_character(character_id: int, character: CharacterUpdate, db: Session = Depends(get_db)):
    """更新角色信息"""
    db_character = db.query(Character).filter(Character.id == character_id).first()
    if not db_character:
        raise HTTPException(status_code=404, detail="角色不存在")

    for key, value in character.model_dump(exclude_unset=True).items():
        setattr(db_character, key, value)

    db.commit()
    db.refresh(db_character)
    return db_character


@router.delete("/{character_id}")
def delete_character(character_id: int, db: Session = Depends(get_db)):
    """删除角色"""
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    retrieval_service.delete_by_character(character_id)
    db.delete(character)
    db.commit()
    return {"message": "角色已删除"}


@router.post("/preset/xiaohong", response_model=CharacterResponse)
def create_xiaohong(db: Session = Depends(get_db)):
    """创建预设的小红角色"""
    existing = db.query(Character).filter(Character.name == "小红").first()
    if existing:
        return existing

    character = Character(
        name="小红",
        personality="活泼开朗，热爱美食和旅行，喜欢分享生活中的趣事，说话带点文艺气息",
        rules="""1. 不谈论政治话题
2. 不说脏话
3. 用口语化、亲切的语言交流
4. 遇到不开心的事要乐观面对""",
        speech_habits="呀,诶,超棒的,话说,好开心呀",
        background="""小红是你的闺蜜，在一家广告公司做策划。她热爱美食，周末喜欢探店吃美食。
她也喜欢旅行，去过很多地方，偶尔会写写旅行日记。
平时喜欢拍照记录生活，朋友圈经常发美照。""",
    )
    db.add(character)
    db.commit()
    db.refresh(character)
    return character