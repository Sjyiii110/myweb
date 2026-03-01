import os
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    DateTime,
    Text,
)
from sqlalchemy.orm import declarative_base, sessionmaker, Session


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./emotion_healer.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    age_group = Column(String(32), nullable=True)  # 小学生 / 中学生 / 大学生 / 打工人
    created_at = Column(DateTime, default=datetime.utcnow)


class ConversationMessage(Base):
    """
    存储用户与每个机器人的完整对话历史
    """

    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), index=True, nullable=False)
    bot_key = Column(String(32), index=True, nullable=False)  # jellyfish / turtle / dolphin
    role = Column(String(16), nullable=False)  # user / assistant
    content = Column(Text, nullable=False)
    mood_tag = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DiaryEntry(Base):
    """
    对话结束后的日记记录（可以是一次对话的摘要）
    """

    __tablename__ = "diary_entries"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), index=True, nullable=False)
    bot_key = Column(String(32), nullable=False)
    content = Column(Text, nullable=False)
    mood_tag = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


def init_db() -> None:
    """初始化数据库表结构"""
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    """
    FastAPI 依赖注入使用：在路由中 `db: Session = Depends(get_db)`
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



