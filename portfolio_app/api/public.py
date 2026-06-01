import hashlib

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session, select

from portfolio_app.core.config import settings
from portfolio_app.core.db import get_session
from portfolio_app.core.limiter import limiter
from portfolio_app.models.schema import (
    ConnectItem,
    ConnectItemRead,
    HeroProfile,
    HeroProfileRead,
    KnowledgeDoc,
    KnowledgeRead,
    Lead,
    LeadCreate,
    Project,
    ProjectRead,
    StackCard,
    StackCardRead,
    StatusResponse,
    TimelineItem,
    TimelineRead,
)

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(session: Session = Depends(get_session)) -> list[Project]:
    statement = (
        select(Project)
        .where(Project.is_published == True)  # noqa: E712
        .order_by(Project.sort_order, Project.updated_at.desc())
    )
    return list(session.exec(statement).all())


@router.get("/knowledge", response_model=list[KnowledgeRead])
def list_knowledge(session: Session = Depends(get_session)) -> list[KnowledgeDoc]:
    statement = (
        select(KnowledgeDoc)
        .where(KnowledgeDoc.is_active == True)  # noqa: E712
        .order_by(KnowledgeDoc.sort_order, KnowledgeDoc.priority, KnowledgeDoc.updated_at.desc())
    )
    return list(session.exec(statement).all())


@router.get("/timeline", response_model=list[TimelineRead])
def list_timeline(session: Session = Depends(get_session)) -> list[TimelineItem]:
    statement = (
        select(TimelineItem)
        .where(TimelineItem.is_active == True)  # noqa: E712
        .order_by(TimelineItem.sort_order, TimelineItem.year.desc(), TimelineItem.updated_at.desc())
    )
    return list(session.exec(statement).all())


@router.get("/hero", response_model=HeroProfileRead)
def get_hero_profile(session: Session = Depends(get_session)) -> HeroProfile:
    profile = session.exec(select(HeroProfile).order_by(HeroProfile.id)).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hero profile not found")
    return profile


@router.get("/stack", response_model=list[StackCardRead])
def list_stack_cards(session: Session = Depends(get_session)) -> list[StackCard]:
    statement = (
        select(StackCard)
        .where(StackCard.is_active == True)  # noqa: E712
        .order_by(StackCard.sort_order, StackCard.updated_at.desc())
    )
    return list(session.exec(statement).all())


@router.get("/connect", response_model=list[ConnectItemRead])
def list_connect_items(session: Session = Depends(get_session)) -> list[ConnectItem]:
    statement = (
        select(ConnectItem)
        .where(ConnectItem.is_active == True)  # noqa: E712
        .order_by(ConnectItem.sort_order, ConnectItem.updated_at.desc())
    )
    return list(session.exec(statement).all())


@router.post("/contact", response_model=StatusResponse)
@limiter.limit(settings.rate_limit_public)
def create_contact(
    request: Request,
    payload: LeadCreate,
    session: Session = Depends(get_session),
) -> StatusResponse:
    if "@" not in payload.email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email")

    client_ip = request.client.host if request.client else "unknown"
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()

    lead = Lead(
        name=payload.name.strip(),
        email=payload.email.strip(),
        message=payload.message.strip(),
        ip_hash=ip_hash,
    )
    session.add(lead)
    session.commit()
    session.refresh(lead)

    return StatusResponse(status="ok", id=lead.id, message="Lead saved")
