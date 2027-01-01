import logging
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Conversation, Message, ConversationSummary
from app.services.llm_service import generate_reply
from app.services.groq_client import classify_groq_error
from app.services.upload_service import process_uploads
from app.services.summary_service import summarize_conversation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["Chatbot"])

RECENT_MESSAGE_COUNT = 8
SUMMARY_TRIGGER_COUNT = 8


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    conversation_id: int | None = None


def update_conversation_summary(db: Session, conversation_id: int):
    summary_record = (
        db.query(ConversationSummary)
        .filter(
            ConversationSummary.conversation_id == conversation_id
        )
        .first()
    )

    last_id = (
        summary_record.last_summarized_message_id
        if summary_record else 0
    )

    pending = (
        db.query(Message)
        .filter(
            Message.conversation_id == conversation_id,
            Message.id > last_id
        )
        .order_by(Message.id.asc())
        .all()
    )

    if len(pending) <= RECENT_MESSAGE_COUNT:
        return summary_record

    candidates = pending[:-RECENT_MESSAGE_COUNT]

    last_complete_index = None

    for index, item in enumerate(candidates):
        if item.role == "assistant":
            last_complete_index = index

    if last_complete_index is None:
        return summary_record

    candidates = candidates[:last_complete_index + 1]

    if len(candidates) < SUMMARY_TRIGGER_COUNT:
        return summary_record

    messages = [
        {"role": item.role, "content": item.content}
        for item in candidates
        if item.role in ("user", "assistant")
    ]

    if not messages:
        return summary_record

    new_summary = summarize_conversation(
        summary_record.summary if summary_record else "",
        messages
    )

    if summary_record is None:
        summary_record = ConversationSummary(
            conversation_id=conversation_id,
            summary=new_summary,
            last_summarized_message_id=candidates[-1].id
        )
        db.add(summary_record)
    else:
        summary_record.summary = new_summary
        summary_record.last_summarized_message_id = candidates[-1].id

    db.commit()
    db.refresh(summary_record)

    logger.info(
        "Conversation %s summarised through message %s",
        conversation_id,
        candidates[-1].id
    )

    return summary_record


@router.get("/status")
def chat_status():
    return {
        "provider": "Groq",
        "model": settings.groq_model,
        "api_key_configured": bool(settings.groq_api_key),
        "context_messages": settings.chat_context_messages,
        "context_token_budget": settings.chat_context_token_budget,
        "status": "configured" if settings.groq_api_key else "awaiting_api_key"
    }


@router.post("")
def chat(data: ChatRequest, db: Session = Depends(get_db)):
    if data.conversation_id is not None:
        conversation = db.get(Conversation, data.conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    else:
        conversation = Conversation(title=data.message[:60])
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=data.message
    )

    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    summary_error = None

    try:
        summary_record = update_conversation_summary(
            db, conversation.id
        )
    except Exception:
        db.rollback()
        logger.exception(
            "Summary update failed for conversation %s",
            conversation.id
        )
        summary_error = "Summary update failed; existing memory retained."
        summary_record = (
            db.query(ConversationSummary)
            .filter(
                ConversationSummary.conversation_id == conversation.id
            )
            .first()
        )

    last_id = (
        summary_record.last_summarized_message_id
        if summary_record else 0
    )

    query = db.query(Message).filter(
        Message.conversation_id == conversation.id
    )

    if last_id:
        history = (
            query.filter(Message.id > last_id)
            .order_by(Message.id.asc())
            .all()
        )
    else:
        history = (
            query.order_by(Message.id.desc())
            .limit(settings.chat_context_messages * 2)
            .all()
        )
        history.reverse()

    messages = [
        {"role": item.role, "content": item.content}
        for item in history
        if item.role in ("user", "assistant")
    ]

    started = perf_counter()

    try:
        result = generate_reply(
            messages,
            conversation_summary=(
                summary_record.summary if summary_record else None
            )
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
    except Exception as exc:
        logger.exception("ModelCraft LLM generation failed")
        status_code, detail = classify_groq_error(exc)
        raise HTTPException(
            status_code=status_code,
            detail=detail
        ) from exc

    latency_ms = round((perf_counter() - started) * 1000, 2)

    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result["content"]
    )

    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return {
        "status": "success",
        "conversation_id": conversation.id,
        "user_message_id": user_message.id,
        "assistant_message_id": assistant_message.id,
        "response": result["content"],
        "provider": "Groq",
        "model": result["model"],
        "finish_reason": result["finish_reason"],
        "response_complete": result["finish_reason"] == "stop",
        "context": result["context"],
        "usage": result["usage"],
        "persistent_memory": {
            "summary_available": summary_record is not None,
            "last_summarized_message_id": last_id,
            "summary_error": summary_error
        },
        "latency_ms": latency_ms
    }


@router.post("/upload")
async def chat_upload(
    message: str = Form(..., min_length=1, max_length=20000),
    conversation_id: int | None = Form(None),
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    uploaded = []

    for file in files:
        data = await file.read(100 * 1024 * 1024 + 1)

        if len(data) > 100 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail=f"{file.filename} exceeds the 100 MB upload limit."
            )

        uploaded.append((
            file.filename,
            file.content_type or "",
            data
        ))

    try:
        attachment_result = process_uploads(uploaded, user_message=message.strip())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Attachment processing failed")
        status_code, detail = classify_groq_error(exc)
        raise HTTPException(
            status_code=status_code,
            detail=detail
        ) from exc

    attachment_context = attachment_result["attachment_context"]

    stored_content = message.strip()

    if attachment_result["attachment_names"]:
        stored_content += (
            "\\n\\nAttached files: "
            + ", ".join(attachment_result["attachment_names"])
        )

    if attachment_context:
        stored_content += (
            "\\n\\nAttachment content and analysis:\\n"
            + attachment_context
        )

    if conversation_id is not None:
        conversation = db.get(Conversation, conversation_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    else:
        conversation = Conversation(title=message.strip()[:60])
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=stored_content
    )

    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    summary_error = None

    try:
        summary_record = update_conversation_summary(db, conversation.id)
    except Exception:
        db.rollback()
        logger.exception(
            "Summary update failed for conversation %s",
            conversation.id
        )
        summary_error = "Summary update failed; existing memory retained."
        summary_record = (
            db.query(ConversationSummary)
            .filter(
                ConversationSummary.conversation_id == conversation.id
            )
            .first()
        )

    last_id = (
        summary_record.last_summarized_message_id
        if summary_record else 0
    )

    query = db.query(Message).filter(
        Message.conversation_id == conversation.id
    )

    if last_id:
        history = query.filter(
            Message.id > last_id
        ).order_by(Message.id.asc()).all()
    else:
        history = query.order_by(
            Message.id.desc()
        ).limit(settings.chat_context_messages * 2).all()
        history.reverse()

    messages = [
        {"role": item.role, "content": item.content}
        for item in history
        if item.role in ("user", "assistant")
    ]

    started = perf_counter()

    try:
        result = generate_reply(
            messages,
            conversation_summary=(
                summary_record.summary if summary_record else None
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Upload chat response generation failed")
        status_code, detail = classify_groq_error(exc)
        raise HTTPException(
            status_code=status_code,
            detail=detail
        ) from exc

    latency_ms = round((perf_counter() - started) * 1000, 2)

    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=result["content"]
    )

    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return {
        "status": "success",
        "conversation_id": conversation.id,
        "user_message_id": user_message.id,
        "assistant_message_id": assistant_message.id,
        "response": result["content"],
        "provider": "Groq",
        "model": result["model"],
        "finish_reason": result["finish_reason"],
        "response_complete": result["finish_reason"] == "stop",
        "attachments": {
            "filenames": attachment_result["attachment_names"],
            "images_processed": attachment_result["image_count"],
            "pdfs_processed": attachment_result["pdf_count"],
            "documents_processed": attachment_result["docx_count"],
            "videos_processed": attachment_result["video_count"],
            "video_durations_seconds": attachment_result["video_durations"]
        },
        "context": result["context"],
        "usage": result["usage"],
        "persistent_memory": {
            "summary_available": summary_record is not None,
            "last_summarized_message_id": last_id,
            "summary_error": summary_error
        },
        "latency_ms": latency_ms
    }
