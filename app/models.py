"""
数据模型定义
包含：角色、事件、对话历史
"""
from datetime import datetime, date

from sqlalchemy import Integer, String, Text, DateTime, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Character(Base):
    """
    角色模型 - 存储聊天角色的设定信息

    比如"小明"：名字、性格、口头禅、行为规则等
    """
    __tablename__ = "characters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="角色名称")
    personality: Mapped[str] = mapped_column(Text, nullable=False, comment="性格描述")
    rules: Mapped[str | None] = mapped_column(Text, nullable=True, comment="行为规则")
    speech_habits: Mapped[str | None] = mapped_column(Text, nullable=True, comment="口头禅，用逗号分隔")
    background: Mapped[str | None] = mapped_column(Text, nullable=True, comment="背景故事")
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="头像URL")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系：一个角色有多个事件
    events: Mapped[list["Event"]] = relationship("Event", back_populates="character", cascade="all, delete-orphan")
    # 关系：一个角色有多条对话
    conversations: Mapped[list["Conversation"]] = relationship("Conversation", back_populates="character", cascade="all, delete-orphan")


class Event(Base):
    """
    事件模型 - 存储角色每天发生的事件

    比如"今天加班"、"吃了火锅"等
    """
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(Integer, ForeignKey("characters.id"), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    event_text: Mapped[str] = mapped_column(Text, nullable=False, comment="事件描述")
    mood: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="情绪状态")
    embedding_id: Mapped[str | None] = mapped_column(String(100), nullable=True, comment="Chroma向量ID")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关系：事件属于某个角色
    character: Mapped["Character"] = relationship("Character", back_populates="events")


class Conversation(Base):
    """
    对话历史模型 - 存储用户和角色的对话记录

    每一次对话（用户说的或AI回复的）都会存一条
    """
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(Integer, ForeignKey("characters.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, comment="user 或 assistant")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # 关系：对话属于某个角色
    character: Mapped["Character"] = relationship("Character", back_populates="conversations")


# 保留原有的 DocumentMeta 模型（如果有的话）
class DocumentMeta(Base):
    """示例表：与向量侧业务可关联的元数据"""
    __tablename__ = "document_meta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    chroma_collection: Mapped[str] = mapped_column(String(256), nullable=False)
    chroma_id: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)