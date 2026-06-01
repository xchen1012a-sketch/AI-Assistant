import hashlib

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from portfolio_app.api.deps import get_current_admin
from portfolio_app.core.db import get_session
from portfolio_app.core.security import hash_password, verify_password
from portfolio_app.models.schema import (
    Admin,
    ConnectItem,
    ConnectItemCreate,
    ConnectItemRead,
    ConnectItemUpdate,
    HeroProfile,
    HeroProfileCreate,
    HeroProfileRead,
    HeroProfileUpdate,
    KnowledgeCreate,
    KnowledgeDoc,
    KnowledgeRead,
    KnowledgeUpdate,
    Lead,
    LeadCreate,
    LeadRead,
    LeadUpdate,
    PasswordChangeRequest,
    Project,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    StackCard,
    StackCardCreate,
    StackCardRead,
    StackCardUpdate,
    StatusResponse,
    TimelineCreate,
    TimelineItem,
    TimelineRead,
    TimelineUpdate,
    utc_now,
)

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin)],
)


def _build_default_hero_profile() -> HeroProfile:
    return HeroProfile(
        nav_brand="Hi, I'm Howie",
        heading="Hi, I'm Howie.",
        subtitle="大数据技术底蕴 | AIGC 实战开发者",
        intro_line_1="> 沉淀自一线真实用户交互经验，",
        intro_line_2="> 将晦涩 AI 转化为好用商业产品。",
        avatar_text="H",
        avatar_image_url="",
        avatar_image_alt="个人头像",
        quote_text='"Build what users need, then scale it."',
        updated_at=utc_now(),
    )


def _normalize_column_span(value: int) -> int:
    return 2 if value == 2 else 1


def _normalize_stack_title(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stack title is required")
    return cleaned


def _normalize_points_text(value: str) -> str:
    normalized_lines = [line.strip() for line in value.splitlines() if line.strip()]
    if not normalized_lines:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Stack points are required")
    return "\n".join(normalized_lines)


def _normalize_connect_label(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Connect label is required")
    return cleaned


def _normalize_connect_value(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Connect value is required")
    return cleaned


def _normalize_required_text(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_name} is required")
    return cleaned


def _normalize_project_link(value: str) -> str:
    cleaned = value.strip()
    return cleaned or "#projects"


def _normalize_project_preview_alt(value: str, title: str) -> str:
    cleaned = value.strip()
    if cleaned:
        return cleaned
    return f"{title} 项目预览图"


def _normalize_timeline_extra_detail(value: str) -> str:
    return value.strip()


def _normalize_knowledge_category(value: str) -> str:
    cleaned = value.strip()
    return cleaned or "技术学习笔记"


def _normalize_knowledge_detail(value: str) -> str:
    return value.strip()


def _normalize_email(value: str, field_name: str = "Email") -> str:
    cleaned = value.strip()
    if not cleaned or "@" not in cleaned:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field_name} is invalid")
    return cleaned


def _build_manual_lead_ip_hash(name: str, email: str) -> str:
    raw = f"admin-manual:{name.strip()}:{email.strip().lower()}:{utc_now().isoformat()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@router.post("/password", response_model=StatusResponse)
def admin_change_password(
    payload: PasswordChangeRequest,
    current_admin: Admin = Depends(get_current_admin),
    session: Session = Depends(get_session),
) -> StatusResponse:
    if current_admin.id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session")

    admin = session.get(Admin, current_admin.id)
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin account not found")

    if not verify_password(payload.current_password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前密码不正确")

    if len(payload.new_password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码至少需要 8 位")

    if verify_password(payload.new_password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码不能与当前密码相同")

    admin.password_hash = hash_password(payload.new_password)
    session.add(admin)
    session.commit()
    return StatusResponse(status="ok", message="密码修改成功")


@router.get("/projects", response_model=list[ProjectRead])
def admin_list_projects(session: Session = Depends(get_session)) -> list[Project]:
    statement = select(Project).order_by(Project.sort_order, Project.updated_at.desc())
    return list(session.exec(statement).all())


@router.get("/projects/{project_id}", response_model=ProjectRead)
def admin_get_project(project_id: int, session: Session = Depends(get_session)) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def admin_create_project(
    payload: ProjectCreate,
    session: Session = Depends(get_session),
) -> Project:
    title = _normalize_required_text(payload.title, "Project title")
    summary = _normalize_required_text(payload.summary, "Project summary")
    details = _normalize_required_text(payload.details, "Project details")
    tags = payload.tags.strip()
    link = _normalize_project_link(payload.link)
    preview_image_url = payload.preview_image_url.strip()
    preview_alt = _normalize_project_preview_alt(payload.preview_alt, title)

    project = Project(
        title=title,
        summary=summary,
        details=details,
        tags=tags,
        link=link,
        preview_image_url=preview_image_url,
        preview_alt=preview_alt,
        is_featured=payload.is_featured,
        is_published=payload.is_published,
        sort_order=payload.sort_order,
        updated_at=utc_now(),
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@router.put("/projects/{project_id}", response_model=ProjectRead)
def admin_update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: Session = Depends(get_session),
) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    updates = payload.model_dump(exclude_unset=True)
    normalized_title = project.title
    if "title" in updates and updates["title"] is not None:
        normalized_title = _normalize_required_text(updates["title"], "Project title")
        project.title = normalized_title

    for key, value in updates.items():
        if key == "title":
            continue
        if key == "summary" and value is not None:
            setattr(project, key, _normalize_required_text(value, "Project summary"))
            continue
        if key == "details" and value is not None:
            setattr(project, key, _normalize_required_text(value, "Project details"))
            continue
        if key == "tags" and value is not None:
            setattr(project, key, value.strip())
            continue
        if key == "link" and value is not None:
            setattr(project, key, _normalize_project_link(value))
            continue
        if key == "preview_image_url" and value is not None:
            setattr(project, key, value.strip())
            continue
        if key == "preview_alt" and value is not None:
            setattr(project, key, _normalize_project_preview_alt(value, normalized_title))
            continue
        setattr(project, key, value)
    project.updated_at = utc_now()

    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@router.delete("/projects/{project_id}", response_model=StatusResponse)
def admin_delete_project(project_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    session.delete(project)
    session.commit()
    return StatusResponse(status="ok", id=project_id, message="Project deleted")


@router.get("/knowledge", response_model=list[KnowledgeRead])
def admin_list_knowledge(session: Session = Depends(get_session)) -> list[KnowledgeDoc]:
    statement = select(KnowledgeDoc).order_by(
        KnowledgeDoc.sort_order,
        KnowledgeDoc.priority,
        KnowledgeDoc.updated_at.desc(),
    )
    return list(session.exec(statement).all())


@router.get("/knowledge/{doc_id}", response_model=KnowledgeRead)
def admin_get_knowledge(doc_id: int, session: Session = Depends(get_session)) -> KnowledgeDoc:
    doc = session.get(KnowledgeDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge doc not found")
    return doc


@router.post("/knowledge", response_model=KnowledgeRead, status_code=status.HTTP_201_CREATED)
def admin_create_knowledge(
    payload: KnowledgeCreate,
    session: Session = Depends(get_session),
) -> KnowledgeDoc:
    doc = KnowledgeDoc(
        category=_normalize_knowledge_category(payload.category),
        title=_normalize_required_text(payload.title, "Knowledge title"),
        detail=_normalize_knowledge_detail(payload.detail),
        content=_normalize_required_text(payload.content, "Knowledge content"),
        sort_order=payload.sort_order,
        priority=payload.priority,
        is_active=payload.is_active,
        updated_at=utc_now(),
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


@router.put("/knowledge/{doc_id}", response_model=KnowledgeRead)
def admin_update_knowledge(
    doc_id: int,
    payload: KnowledgeUpdate,
    session: Session = Depends(get_session),
) -> KnowledgeDoc:
    doc = session.get(KnowledgeDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge doc not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "category" and value is not None:
            setattr(doc, key, _normalize_knowledge_category(value))
            continue
        if key == "title" and value is not None:
            setattr(doc, key, _normalize_required_text(value, "Knowledge title"))
            continue
        if key == "detail" and value is not None:
            setattr(doc, key, _normalize_knowledge_detail(value))
            continue
        if key == "content" and value is not None:
            setattr(doc, key, _normalize_required_text(value, "Knowledge content"))
            continue
        setattr(doc, key, value)
    doc.updated_at = utc_now()

    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


@router.delete("/knowledge/{doc_id}", response_model=StatusResponse)
def admin_delete_knowledge(doc_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    doc = session.get(KnowledgeDoc, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge doc not found")

    session.delete(doc)
    session.commit()
    return StatusResponse(status="ok", id=doc_id, message="Knowledge doc deleted")


@router.get("/timeline", response_model=list[TimelineRead])
def admin_list_timeline(session: Session = Depends(get_session)) -> list[TimelineItem]:
    statement = select(TimelineItem).order_by(
        TimelineItem.sort_order,
        TimelineItem.year.desc(),
        TimelineItem.updated_at.desc(),
    )
    return list(session.exec(statement).all())


@router.get("/timeline/{item_id}", response_model=TimelineRead)
def admin_get_timeline_item(item_id: int, session: Session = Depends(get_session)) -> TimelineItem:
    item = session.get(TimelineItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timeline item not found")
    return item


@router.post("/timeline", response_model=TimelineRead, status_code=status.HTTP_201_CREATED)
def admin_create_timeline(
    payload: TimelineCreate,
    session: Session = Depends(get_session),
) -> TimelineItem:
    item = TimelineItem(
        year=payload.year,
        title=_normalize_required_text(payload.title, "Timeline title"),
        detail=_normalize_required_text(payload.detail, "Timeline detail"),
        extra_detail=_normalize_timeline_extra_detail(payload.extra_detail),
        sort_order=payload.sort_order,
        is_active=payload.is_active,
        updated_at=utc_now(),
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/timeline/{item_id}", response_model=TimelineRead)
def admin_update_timeline(
    item_id: int,
    payload: TimelineUpdate,
    session: Session = Depends(get_session),
) -> TimelineItem:
    item = session.get(TimelineItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timeline item not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "title" and value is not None:
            setattr(item, key, _normalize_required_text(value, "Timeline title"))
            continue
        if key == "detail" and value is not None:
            setattr(item, key, _normalize_required_text(value, "Timeline detail"))
            continue
        if key == "extra_detail" and value is not None:
            setattr(item, key, _normalize_timeline_extra_detail(value))
            continue
        setattr(item, key, value)
    item.updated_at = utc_now()

    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/timeline/{item_id}", response_model=StatusResponse)
def admin_delete_timeline(item_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    item = session.get(TimelineItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timeline item not found")

    session.delete(item)
    session.commit()
    return StatusResponse(status="ok", id=item_id, message="Timeline item deleted")


@router.get("/hero", response_model=HeroProfileRead)
def admin_get_hero(session: Session = Depends(get_session)) -> HeroProfile:
    profile = session.exec(select(HeroProfile).order_by(HeroProfile.id)).first()
    if profile:
        return profile

    profile = _build_default_hero_profile()
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@router.post("/hero", response_model=HeroProfileRead, status_code=status.HTTP_201_CREATED)
def admin_create_hero(
    payload: HeroProfileCreate,
    session: Session = Depends(get_session),
) -> HeroProfile:
    existing = session.exec(select(HeroProfile).order_by(HeroProfile.id)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hero profile already exists. Use PUT /api/admin/hero to update it.",
        )

    profile = HeroProfile(
        nav_brand=_normalize_required_text(payload.nav_brand, "Hero nav_brand"),
        heading=_normalize_required_text(payload.heading, "Hero heading"),
        subtitle=_normalize_required_text(payload.subtitle, "Hero subtitle"),
        intro_line_1=_normalize_required_text(payload.intro_line_1, "Hero intro_line_1"),
        intro_line_2=_normalize_required_text(payload.intro_line_2, "Hero intro_line_2"),
        avatar_text=_normalize_required_text(payload.avatar_text, "Hero avatar_text"),
        avatar_image_url=payload.avatar_image_url.strip(),
        avatar_image_alt=_normalize_required_text(payload.avatar_image_alt, "Hero avatar_image_alt"),
        quote_text=_normalize_required_text(payload.quote_text, "Hero quote_text"),
        updated_at=utc_now(),
    )
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@router.put("/hero", response_model=HeroProfileRead)
def admin_update_hero(
    payload: HeroProfileUpdate,
    session: Session = Depends(get_session),
) -> HeroProfile:
    profile = session.exec(select(HeroProfile).order_by(HeroProfile.id)).first()
    if not profile:
        profile = _build_default_hero_profile()

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(profile, key, value)
    profile.updated_at = utc_now()

    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@router.delete("/hero", response_model=StatusResponse)
def admin_delete_hero(session: Session = Depends(get_session)) -> StatusResponse:
    profile = session.exec(select(HeroProfile).order_by(HeroProfile.id)).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hero profile not found")

    profile_id = profile.id
    session.delete(profile)
    session.commit()
    return StatusResponse(status="ok", id=profile_id, message="Hero profile deleted")


@router.get("/stack", response_model=list[StackCardRead])
def admin_list_stack_cards(session: Session = Depends(get_session)) -> list[StackCard]:
    statement = select(StackCard).order_by(StackCard.sort_order, StackCard.updated_at.desc())
    return list(session.exec(statement).all())


@router.get("/stack/{card_id}", response_model=StackCardRead)
def admin_get_stack_card(card_id: int, session: Session = Depends(get_session)) -> StackCard:
    card = session.get(StackCard, card_id)
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stack card not found")
    return card


@router.post("/stack", response_model=StackCardRead, status_code=status.HTTP_201_CREATED)
def admin_create_stack_card(
    payload: StackCardCreate,
    session: Session = Depends(get_session),
) -> StackCard:
    card = StackCard(
        title=_normalize_stack_title(payload.title),
        points_text=_normalize_points_text(payload.points_text),
        column_span=_normalize_column_span(payload.column_span),
        sort_order=payload.sort_order,
        is_active=payload.is_active,
        updated_at=utc_now(),
    )
    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@router.put("/stack/{card_id}", response_model=StackCardRead)
def admin_update_stack_card(
    card_id: int,
    payload: StackCardUpdate,
    session: Session = Depends(get_session),
) -> StackCard:
    card = session.get(StackCard, card_id)
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stack card not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "column_span" and value is not None:
            setattr(card, key, _normalize_column_span(value))
            continue
        if key == "title" and value is not None:
            setattr(card, key, _normalize_stack_title(value))
            continue
        if key == "points_text" and value is not None:
            setattr(card, key, _normalize_points_text(value))
            continue
        setattr(card, key, value)
    card.updated_at = utc_now()

    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@router.delete("/stack/{card_id}", response_model=StatusResponse)
def admin_delete_stack_card(card_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    card = session.get(StackCard, card_id)
    if not card:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stack card not found")

    session.delete(card)
    session.commit()
    return StatusResponse(status="ok", id=card_id, message="Stack card deleted")


@router.get("/connect", response_model=list[ConnectItemRead])
def admin_list_connect_items(session: Session = Depends(get_session)) -> list[ConnectItem]:
    statement = select(ConnectItem).order_by(ConnectItem.sort_order, ConnectItem.updated_at.desc())
    return list(session.exec(statement).all())


@router.get("/connect/{item_id}", response_model=ConnectItemRead)
def admin_get_connect_item(item_id: int, session: Session = Depends(get_session)) -> ConnectItem:
    item = session.get(ConnectItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connect item not found")
    return item


@router.post("/connect", response_model=ConnectItemRead, status_code=status.HTTP_201_CREATED)
def admin_create_connect_item(
    payload: ConnectItemCreate,
    session: Session = Depends(get_session),
) -> ConnectItem:
    item = ConnectItem(
        label=_normalize_connect_label(payload.label),
        value=_normalize_connect_value(payload.value),
        sort_order=payload.sort_order,
        is_active=payload.is_active,
        updated_at=utc_now(),
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/connect/{item_id}", response_model=ConnectItemRead)
def admin_update_connect_item(
    item_id: int,
    payload: ConnectItemUpdate,
    session: Session = Depends(get_session),
) -> ConnectItem:
    item = session.get(ConnectItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connect item not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "label" and value is not None:
            setattr(item, key, _normalize_connect_label(value))
            continue
        if key == "value" and value is not None:
            setattr(item, key, _normalize_connect_value(value))
            continue
        setattr(item, key, value)
    item.updated_at = utc_now()

    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/connect/{item_id}", response_model=StatusResponse)
def admin_delete_connect_item(item_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    item = session.get(ConnectItem, item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connect item not found")

    session.delete(item)
    session.commit()
    return StatusResponse(status="ok", id=item_id, message="Connect item deleted")


@router.get("/leads", response_model=list[LeadRead])
def admin_list_leads(session: Session = Depends(get_session)) -> list[Lead]:
    statement = select(Lead).order_by(Lead.created_at.desc())
    return list(session.exec(statement).all())


@router.get("/leads/{lead_id}", response_model=LeadRead)
def admin_get_lead(lead_id: int, session: Session = Depends(get_session)) -> Lead:
    lead = session.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    return lead


@router.post("/leads", response_model=LeadRead, status_code=status.HTTP_201_CREATED)
def admin_create_lead(
    payload: LeadCreate,
    session: Session = Depends(get_session),
) -> Lead:
    lead = Lead(
        name=_normalize_required_text(payload.name, "Lead name"),
        email=_normalize_email(payload.email, "Lead email"),
        message=_normalize_required_text(payload.message, "Lead message"),
        ip_hash=_build_manual_lead_ip_hash(payload.name, payload.email),
        created_at=utc_now(),
    )
    session.add(lead)
    session.commit()
    session.refresh(lead)
    return lead


@router.put("/leads/{lead_id}", response_model=LeadRead)
def admin_update_lead(
    lead_id: int,
    payload: LeadUpdate,
    session: Session = Depends(get_session),
) -> Lead:
    lead = session.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if key == "name" and value is not None:
            setattr(lead, key, _normalize_required_text(value, "Lead name"))
            continue
        if key == "email" and value is not None:
            setattr(lead, key, _normalize_email(value, "Lead email"))
            continue
        if key == "message" and value is not None:
            setattr(lead, key, _normalize_required_text(value, "Lead message"))
            continue
        setattr(lead, key, value)

    session.add(lead)
    session.commit()
    session.refresh(lead)
    return lead


@router.delete("/leads/{lead_id}", response_model=StatusResponse)
def admin_delete_lead(lead_id: int, session: Session = Depends(get_session)) -> StatusResponse:
    lead = session.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    session.delete(lead)
    session.commit()
    return StatusResponse(status="ok", id=lead_id, message="Lead deleted")

