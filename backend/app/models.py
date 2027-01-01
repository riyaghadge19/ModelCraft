from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime,
    ForeignKey, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base


def current_time():
    return datetime.now(timezone.utc)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, default="New conversation")
    created_at = Column(DateTime(timezone=True), default=current_time)
    updated_at = Column(DateTime(timezone=True), default=current_time, onupdate=current_time)

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan"
    )

    analyses = relationship(
        "AnalysisResult",
        back_populates="conversation"
    )

    summary = relationship(
        "ConversationSummary",
        back_populates="conversation",
        uselist=False,
        cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=current_time)

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    module = Column(String(100), nullable=False)
    input_type = Column(String(50), nullable=False)
    input_summary = Column(Text, nullable=True)
    status = Column(String(30), nullable=False, default="pending")
    findings = Column(JSON, nullable=False, default=list)
    evidence = Column(JSON, nullable=False, default=list)
    limitations = Column(JSON, nullable=False, default=list)
    result_text = Column(Text, nullable=True)
    execution_metadata = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), default=current_time)

    conversation = relationship(
        "Conversation",
        back_populates="analyses"
    )


class ConversationSummary(Base):
    __tablename__ = "conversation_summaries"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )
    summary = Column(Text, nullable=False)
    last_summarized_message_id = Column(
        Integer,
        nullable=False,
        default=0
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=current_time,
        onupdate=current_time
    )

    conversation = relationship(
        "Conversation",
        back_populates="summary"
    )
