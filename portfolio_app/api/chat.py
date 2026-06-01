import json
from typing import Any

from fastapi import APIRouter, Body, HTTPException, status
from fastapi.responses import StreamingResponse

from portfolio_app.api.deps import DBSession
from portfolio_app.models.schema import (
    HeroProfile,
    KnowledgeDoc,
    Project,
    StackCard,
    TimelineItem,
)
from portfolio_app.services.llm_service import stream_answer

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _sanitize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


@router.post("/stream")
async def chat_stream(
    payload: dict[str, Any] = Body(...),
    db: DBSession = None,
) -> StreamingResponse:
    """Stream chat response based on portfolio context."""
    user_text = _sanitize_text(payload.get("message"))
    if not user_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="message is required",
        )

    # ---- Hero profile ----
    hero_row = db.query(HeroProfile).order_by(HeroProfile.id).first() if db else None
    hero_data: dict[str, str] = {}
    if hero_row:
        hero_data = {
            "heading": hero_row.heading,
            "subtitle": hero_row.subtitle,
            "intro_line_1": hero_row.intro_line_1,
            "intro_line_2": hero_row.intro_line_2,
            "quote_text": hero_row.quote_text,
        }

    # ---- Stack cards ----
    stack_rows = (
        db.query(StackCard)
        .filter(StackCard.is_active == True)  # noqa: E712
        .order_by(StackCard.sort_order)
        .all()
        if db
        else []
    )
    stack_data = [
        {"title": s.title, "points": s.points_text}
        for s in stack_rows
    ]

    # ---- Knowledge docs ----
    knowledge_rows = (
        db.query(KnowledgeDoc)
        .filter(KnowledgeDoc.is_active == True)  # noqa: E712
        .order_by(KnowledgeDoc.priority, KnowledgeDoc.sort_order)
        .all()
        if db
        else []
    )
    knowledge_data = [
        {
            "title": k.title,
            "category": k.category,
            "detail": k.detail,
            "content": k.content,
        }
        for k in knowledge_rows
    ]

    # ---- Projects ----
    project_rows = (
        db.query(Project)
        .filter(Project.is_published == True)  # noqa: E712
        .order_by(Project.sort_order)
        .all()
        if db
        else []
    )
    projects_data = [
        {
            "title": p.title,
            "summary": p.summary,
            "details": p.details,
            "tags": p.tags,
        }
        for p in project_rows
    ]

    # ---- Timeline ----
    timeline_rows = (
        db.query(TimelineItem)
        .filter(TimelineItem.is_active == True)  # noqa: E712
        .order_by(TimelineItem.year.desc(), TimelineItem.sort_order)
        .all()
        if db
        else []
    )
    timeline_data = [
        {
            "year": t.year,
            "title": t.title,
            "detail": t.detail,
            "extra_detail": t.extra_detail,
        }
        for t in timeline_rows
    ]

    async def event_stream():
        try:
            async for delta in stream_answer(
                user_text,
                hero=hero_data,
                stack_items=stack_data,
                knowledge_items=knowledge_data,
                projects=projects_data,
                timeline_items=timeline_data,
            ):
                data = json.dumps({"delta": delta}, ensure_ascii=False)
                yield f"data: {data}\n\n"
            yield "event: end\ndata: [DONE]\n\n"
        except Exception as e:
            error_msg = f"处理消息时出错: {str(e)}"
            data = json.dumps({"error": error_msg}, ensure_ascii=False)
            yield f"data: {data}\n\n"
            yield "event: end\ndata: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
