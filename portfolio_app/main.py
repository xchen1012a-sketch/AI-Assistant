from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import json
import logging
import os
import re
import secrets
import sys
import unicodedata
import uuid
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import quote

import httpx
from fastapi import Body, Depends, FastAPI, File, Header, HTTPException, Request, UploadFile, status
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from passlib.exc import UnknownHashError
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

# Support running from `portfolio_app` directory via `python main.py` or `uvicorn main:app`.
if __package__ in (None, ""):
    project_root = Path(__file__).resolve().parent.parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from portfolio_app.core.config import settings
from portfolio_app.core.limiter import limiter
from portfolio_app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from portfolio_app.database import (
    AppConfig,
    Base,
    Lead,
    ListItem,
    Project,
    ProjectDetailPage,
    engine,
    get_db,
)
from portfolio_app.models.schema import Admin

# Initialize database
Base.metadata.create_all(bind=engine)
Admin.__table__.create(bind=engine, checkfirst=True)

APP_TITLE = settings.app_name
ADMIN_USERNAME = settings.admin_username
ADMIN_PASSWORD = settings.admin_password
ADMIN_TOKEN = settings.admin_token
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = BASE_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title=APP_TITLE)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS configuration
cors_origins = settings.cors_origins_list

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

CONFIG_KEYS = {"hero", "resume", "blocks"}
UPLOAD_EXTS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".svg",
    ".gif",
    ".bmp",
    ".jfif",
    ".avif",
    ".heic",
    ".heif",
    ".mp4",
    ".webm",
    ".mov",
    ".avi",
    ".mkv",
}
UPLOAD_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/svg+xml",
    "image/gif",
    "image/bmp",
    "image/avif",
    "image/heic",
    "image/heif",
    "video/mp4",
    "video/webm",
    "video/quicktime",
    "video/x-msvideo",
    "video/x-matroska",
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB for images
MAX_VIDEO_UPLOAD_BYTES = 100 * 1024 * 1024  # 100MB for videos
DEFAULT_TIMELINE_YEAR = 2026
BUSINESS_INSIGHT_CATEGORY = "business"
PROJECT_FIELDS = (
    "title",
    "summary",
    "tags",
    "page_content",
    "preview_image_url",
    "metric_1_label",
    "metric_1_value",
    "metric_2_label",
    "metric_2_value",
    "metric_3_label",
    "metric_3_value",
    "sort_order",
)
PROJECT_PAGE_DEFAULT_CONTENT = (
    "## 项目背景\n"
    "补充项目背景、目标用户与业务约束。\n\n"
    "## 核心方案\n"
    "- 方案设计\n"
    "- 技术取舍\n"
    "- 工程落地\n\n"
    "## 结果与复盘\n"
    "补充关键指标、业务收益与下一步迭代。"
)
RESUME_FIELDS = (
    "name",
    "title",
    "email",
    "location",
    "availability",
    "intent_title",
    "intent_season",
    "intent_summary",
    "intent_details",
    "profile_title",
    "profile_details",
    "edu_school",
    "edu_time",
    "edu_title",
    "edu_details",
    "skill_core",
    "skill_ai",
)
RESUME_DEFAULTS = {field: "" for field in RESUME_FIELDS}
HERO_DEFAULTS = {
    "nav_brand": "Hi, I'm Howie",
    "heading": "Hi, I'm Howie.",
    "subtitle": "AIGC 应用开发者",
    "intro_line_1": "深耕真实业务场景，重视用户体验与工程质量。",
    "intro_line_2": "把 AI 能力做成可运行、可维护、可交付的产品。",
    "avatar_text": "H",
    "avatar_image_url": "",
    "avatar_image_alt": "个人头像",
    "quote_text": "Build what users need, then scale it.",
}
BLOCKS_DEFAULTS = {
    "code_title": "纯异步\n流式架构",
    "code_desc": "用异步接口、流式响应和业务上下文组织稳定的 AI 应用交付链路。",
    "code_snippet": (
        '@app.post("/api/v1/audit/stream")\n'
        "async def stream_audit_report(query: str):\n"
        "    context = await rag_engine.asearch(query, top_k=5)\n"
        "    prompt = inject_business_context(context)\n"
        "    return EventSourceResponse(llm.astream(prompt))"
    ),
    "manifesto_line1": "AI 不该只是炫技演示。",
    "manifesto_line2": "它必须成为可靠、可维护、可交付的工具。",
    "manifesto_highlight": "同理心驱动的工程落地",
    "manifesto_body": "从真实需求出发，把复杂技术压缩成稳定产品能力。",
}
RESUME_FIELD_ALIASES = {
    "intent_desc": "intent_summary",
    "intent_description": "intent_summary",
    "intent_subtitle": "intent_summary",
    "intent_detail": "intent_details",
    "intent_points": "intent_details",
    "profile_summary": "profile_title",
    "profile_subtitle": "profile_title",
    "profile_info": "profile_details",
    "personal_details": "profile_details",
    "education_school": "edu_school",
    "education_time": "edu_time",
    "education_title": "edu_title",
    "education_details": "edu_details",
    "edu_major": "edu_school",
    "edu_desc": "edu_details",
    "core_skills": "skill_core",
    "skills_core": "skill_core",
    "skills": "skill_core",
    "ai_skills": "skill_ai",
    "skills_ai": "skill_ai",
    "email_address": "email",
    "city": "location",
    "arrive_time": "availability",
    "arrival": "availability",
}


class AdminResumeFullPayload(BaseModel):
    resume: dict[str, Any] = Field(default_factory=dict)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    practices: list[dict[str, Any]] = Field(default_factory=list)
    timeline: list[dict[str, Any]] = Field(default_factory=list)


class AdminLoginPayload(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=255)


class AdminPasswordChangePayload(BaseModel):
    current_password: str = Field(min_length=1, max_length=255)
    new_password: str = Field(min_length=8, max_length=255)


class MessageRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    content: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="before")
    @classmethod
    def map_legacy_message_field(cls, data: Any) -> Any:
        if isinstance(data, dict) and "content" not in data and "message" in data:
            normalized = dict(data)
            normalized["content"] = normalized.get("message")
            return normalized
        return data

    @field_validator("name", "email", "content")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        normalized = str(value or "").strip()
        if not normalized:
            raise ValueError("All fields are required")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip()
        if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
            raise ValueError("Invalid email")
        return normalized


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = BASE_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
Base.metadata.create_all(bind=engine)

app = FastAPI(title=APP_TITLE)
# 与第一处 app 一致：使用 settings 的 CORS（会从 .env 正确读取），避免 OPTIONS 预检 400
cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")


def _sanitize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _sanitize_sort_order(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


def _build_bark_url(payload: MessageRequest) -> str:
    bark_base_url = str(settings.bark_base_url or "https://api.day.app").strip().rstrip("/")
    bark_key = str(settings.bark_key or "").strip()
    title = quote(
        f"{payload.name}\u7559\u4e0b\u4e86\u8054\u7cfb\u65b9\u5f0f:{payload.email}",
        safe="",
    )
    body = quote(payload.content, safe="")
    return f"{bark_base_url}/{quote(bark_key, safe='')}/{title}/{body}"


async def _send_bark_notification(payload: MessageRequest) -> tuple[bool, str]:
    bark_key = str(settings.bark_key or "").strip()
    if not bark_key:
        return False, "BARK_KEY is not configured"

    try:
        async with httpx.AsyncClient(timeout=settings.bark_timeout_seconds) as client:
            response = await client.get(_build_bark_url(payload))
    except httpx.RequestError as exc:
        logger.warning("Bark request failed: %s", exc)
        return False, str(exc)

    if response.is_success:
        return True, ""

    bark_error = f"Bark returned {response.status_code}"
    try:
        bark_payload = response.json()
    except ValueError:
        bark_payload = {}

    if isinstance(bark_payload, dict):
        bark_message = bark_payload.get("message") or bark_payload.get("detail")
        if bark_message:
            bark_error = str(bark_message).strip()

    logger.warning("Bark push failed with status %s: %s", response.status_code, bark_error)
    return False, bark_error


def _save_message_lead(request: Request, payload: MessageRequest, db: Session) -> Lead:
    client_ip = request.client.host if request.client else "unknown"
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()

    lead = Lead(name=payload.name, email=payload.email, message=payload.content, ip_hash=ip_hash)
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def _normalize_resume_payload(payload: Any) -> dict[str, str]:
    normalized = dict(RESUME_DEFAULTS)
    if not isinstance(payload, dict):
        return normalized

    source = dict(payload)
    for alias, canonical in RESUME_FIELD_ALIASES.items():
        if canonical in source:
            continue
        if alias in source:
            source[canonical] = source.get(alias)

    for field in RESUME_FIELDS:
        if field in source:
            normalized[field] = _sanitize_text(source.get(field))
    return normalized


def _normalize_text_config(payload: Any, defaults: dict[str, str]) -> dict[str, str]:
    normalized = {key: _sanitize_text(value) for key, value in defaults.items()}
    if not isinstance(payload, dict):
        return normalized

    for key, value in payload.items():
        if key in normalized:
            normalized[key] = _sanitize_text(value)
        elif value is not None:
            normalized[key] = _sanitize_text(value)
    return normalized


def _get_hero_value(db: Session) -> dict[str, str]:
    return _normalize_text_config(_get_config_value(db, "hero"), HERO_DEFAULTS)


def _get_blocks_value(db: Session) -> dict[str, str]:
    return _normalize_text_config(_get_config_value(db, "blocks"), BLOCKS_DEFAULTS)


def _normalize_config_payload(config_key: str, payload: Any) -> dict[str, Any]:
    if config_key == "resume":
        return _normalize_resume_payload(payload)
    if config_key == "hero":
        return _normalize_text_config(payload, HERO_DEFAULTS)
    if config_key == "blocks":
        return _normalize_text_config(payload, BLOCKS_DEFAULTS)
    return payload if isinstance(payload, dict) else {}


def _get_resume_value(db: Session) -> dict[str, str]:
    return _normalize_resume_payload(_get_config_value(db, "resume"))


def _extract_year(text: str, fallback: int = DEFAULT_TIMELINE_YEAR) -> int:
    match = re.search(r"(19|20)\d{2}", text)
    if not match:
        return fallback
    try:
        return int(match.group(0))
    except ValueError:
        return fallback


def _require_config_key(config_key: str) -> str:
    key = config_key.strip().lower()
    if key not in CONFIG_KEYS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Config key not found")
    return key


def _get_config_value(db: Session, config_key: str) -> dict[str, Any]:
    cfg = db.query(AppConfig).filter(AppConfig.key == config_key).first()
    if not cfg:
        return {}
    value = cfg.value if isinstance(cfg.value, dict) else {}
    return value


def _upsert_config(db: Session, config_key: str, payload: dict[str, Any]) -> None:
    cfg = db.query(AppConfig).filter(AppConfig.key == config_key).first()
    if not cfg:
        cfg = AppConfig(key=config_key, value=payload)
        db.add(cfg)
    else:
        cfg.value = payload
    db.commit()


def _sanitize_project_payload(payload: dict[str, Any]) -> dict[str, Any]:
    tags_raw = payload.get("tags", payload.get("project_tags"))
    if isinstance(tags_raw, list):
        tags = ",".join(_sanitize_text(item) for item in tags_raw if _sanitize_text(item))
    else:
        tags = _sanitize_text(tags_raw)

    return {
        "title": _sanitize_text(payload.get("title")),
        "summary": _sanitize_text(payload.get("summary")),
        "tags": tags,
        "page_content": _sanitize_text(payload.get("page_content", payload.get("details"))),
        "preview_image_url": _sanitize_text(payload.get("preview_image_url", payload.get("image_url"))),
        "metric_1_label": _sanitize_text(payload.get("metric_1_label")),
        "metric_1_value": _sanitize_text(payload.get("metric_1_value")),
        "metric_2_label": _sanitize_text(payload.get("metric_2_label")),
        "metric_2_value": _sanitize_text(payload.get("metric_2_value")),
        "metric_3_label": _sanitize_text(payload.get("metric_3_label")),
        "metric_3_value": _sanitize_text(payload.get("metric_3_value")),
        "sort_order": _sanitize_sort_order(payload.get("sort_order", payload.get("sortOrder"))),
    }


def _slugify(value: str, fallback: str = "project") -> str:
    raw = _sanitize_text(value)
    if raw:
        raw = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", raw.lower()).strip("-")
    return slug or fallback


def _next_unique_project_route_slug(
    db: Session,
    raw_slug: str,
    *,
    exclude_page_id: int | None = None,
) -> str:
    max_len = 170
    base_slug = _slugify(raw_slug or "project")[:max_len] or "project"
    candidate = base_slug
    suffix = 2

    while True:
        existing = db.query(ProjectDetailPage).filter(ProjectDetailPage.route_slug == candidate).first()
        if not existing or (exclude_page_id is not None and existing.id == exclude_page_id):
            return candidate

        suffix_text = f"-{suffix}"
        available_len = max_len - len(suffix_text)
        trimmed_base = base_slug[:available_len] if available_len > 0 else base_slug
        candidate = f"{trimmed_base}{suffix_text}"
        suffix += 1


def _project_title(project: Project | None, fallback: str = "项目详情") -> str:
    if project:
        title = _sanitize_text(project.title)
        if title:
            return title
    return fallback


def _build_project_detail_payload(payload: dict[str, Any], project: Project | None = None) -> dict[str, Any]:
    route_slug = _sanitize_text(payload.get("route_slug"))
    page_title = _sanitize_text(payload.get("page_title")) or _sanitize_text(payload.get("title"))
    page_subtitle = _sanitize_text(payload.get("page_subtitle")) or _sanitize_text(payload.get("summary"))
    page_content = _sanitize_text(payload.get("page_content", payload.get("content", payload.get("markdown"))))

    if not page_title:
        page_title = _project_title(project)
    if not page_subtitle and project:
        page_subtitle = _sanitize_text(project.summary)
    if not page_content and project:
        page_content = _sanitize_text(project.page_content)
    if not page_content:
        page_content = PROJECT_PAGE_DEFAULT_CONTENT

    slug_source = route_slug or page_title or _project_title(project, "project")
    
    # 处理媒体资源
    media_images = payload.get("media_images", [])
    media_videos = payload.get("media_videos", [])
    
    if not isinstance(media_images, list):
        media_images = []
    if not isinstance(media_videos, list):
        media_videos = []
    
    return {
        "route_slug": _slugify(slug_source),
        "page_title": page_title,
        "page_subtitle": page_subtitle,
        "page_content": page_content,
        "media_images": media_images,
        "media_videos": media_videos,
    }


def _ensure_project_detail_page(
    db: Session,
    project: Project,
    payload: dict[str, Any] | None = None,
    *,
    commit: bool = False,
) -> ProjectDetailPage:
    if not isinstance(project.id, int):
        db.flush()
    if not isinstance(project.id, int):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Project id is missing")

    detail_page = db.query(ProjectDetailPage).filter(ProjectDetailPage.project_id == project.id).first()
    detail_payload = _build_project_detail_payload(payload or {}, project)

    base_slug = detail_payload["route_slug"]
    if detail_page and _sanitize_text(detail_page.route_slug):
        base_slug = _sanitize_text(detail_page.route_slug)

    unique_slug = _next_unique_project_route_slug(
        db,
        base_slug,
        exclude_page_id=detail_page.id if detail_page else None,
    )

    if not detail_page:
        detail_page = ProjectDetailPage(
            project_id=project.id,
            created_at=datetime.utcnow(),
        )

    detail_page.route_slug = unique_slug
    detail_page.page_title = detail_payload["page_title"]
    detail_page.page_subtitle = detail_payload["page_subtitle"]
    detail_page.page_content = detail_payload["page_content"]
    detail_page.media_images = detail_payload.get("media_images", [])
    detail_page.media_videos = detail_payload.get("media_videos", [])
    detail_page.updated_at = datetime.utcnow()
    flag_modified(detail_page, 'media_images')
    flag_modified(detail_page, 'media_videos')
    db.add(detail_page)

    if commit:
        db.commit()
        db.refresh(detail_page)
    else:
        db.flush()
    return detail_page


def _ensure_all_project_detail_pages(db: Session) -> None:
    projects = db.query(Project).all()
    pages = db.query(ProjectDetailPage).all()
    page_by_project_id = {page.project_id: page for page in pages if isinstance(page.project_id, int)}

    changed = False
    for project in projects:
        if not isinstance(project.id, int):
            continue
        page = page_by_project_id.get(project.id)
        if page is None:
            _ensure_project_detail_page(db, project, commit=False)
            changed = True
            continue
        if not _sanitize_text(page.route_slug):
            page.route_slug = _next_unique_project_route_slug(
                db,
                _project_title(project, f"project-{project.id}"),
                exclude_page_id=page.id,
            )
            page.updated_at = datetime.utcnow()
            db.add(page)
            changed = True

    if changed:
        db.commit()


def _project_detail_map(db: Session) -> dict[int, ProjectDetailPage]:
    pages = db.query(ProjectDetailPage).all()
    return {page.project_id: page for page in pages if isinstance(page.project_id, int)}


def _serialize_project(project: Project, detail_page: ProjectDetailPage | None = None) -> dict[str, Any]:
    data = {"id": project.id}
    for field in PROJECT_FIELDS:
        data[field] = getattr(project, field, "")

    route_slug = _sanitize_text(detail_page.route_slug) if detail_page else ""
    detail_route = f"/projects/{route_slug}" if route_slug else ""

    if not detail_route and isinstance(project.id, int):
        detail_route = f"/project.html?id={project.id}"

    data["route_slug"] = route_slug
    data["detail_route"] = detail_route
    data["link"] = detail_route or "#projects"
    return data


def _upsert_project(db: Session, payload: dict[str, Any]) -> Project:
    item_id = payload.get("id")
    data = _sanitize_project_payload(payload)

    if isinstance(item_id, int) and item_id > 0:
        project = db.query(Project).filter(Project.id == item_id).first()
        if project:
            for key, value in data.items():
                setattr(project, key, value)
            db.add(project)
            db.flush()
            return project

    project = Project(**data)
    db.add(project)
    db.flush()
    return project


def _serialize_project_page(page: ProjectDetailPage, project: Project | None = None) -> dict[str, Any]:
    page_title = _sanitize_text(page.page_title)
    page_subtitle = _sanitize_text(page.page_subtitle)
    page_content = _sanitize_text(page.page_content)

    if project:
        if not page_title:
            page_title = _project_title(project)
        if not page_subtitle:
            page_subtitle = _sanitize_text(project.summary)
        if not page_content:
            page_content = _sanitize_text(project.page_content)

    if not page_content:
        page_content = PROJECT_PAGE_DEFAULT_CONTENT

    project_tags = _sanitize_text(project.tags) if project else ""

    route_slug = _sanitize_text(page.route_slug)
    detail_route = f"/projects/{route_slug}" if route_slug else ""
    if not detail_route and project and isinstance(project.id, int):
        detail_route = f"/project.html?id={project.id}"

    # 处理媒体资源
    media_images = list(page.media_images) if page.media_images else []
    media_videos = list(page.media_videos) if page.media_videos else []
    
    if not isinstance(media_images, list):
        media_images = []
    if not isinstance(media_videos, list):
        media_videos = []

    return {
        "id": page.id,
        "project_id": page.project_id,
        "project_title": _project_title(project, ""),
        "project_summary": _sanitize_text(project.summary) if project else "",
        "project_preview_image_url": _sanitize_text(project.preview_image_url) if project else "",
        "project_metric_1_label": _sanitize_text(project.metric_1_label) if project else "",
        "project_metric_1_value": _sanitize_text(project.metric_1_value) if project else "",
        "project_metric_2_label": _sanitize_text(project.metric_2_label) if project else "",
        "project_metric_2_value": _sanitize_text(project.metric_2_value) if project else "",
        "project_metric_3_label": _sanitize_text(project.metric_3_label) if project else "",
        "project_metric_3_value": _sanitize_text(project.metric_3_value) if project else "",
        "tags": project_tags,
        "project_tags": project_tags,
        "route_slug": route_slug,
        "detail_route": detail_route,
        "page_title": page_title,
        "page_subtitle": page_subtitle,
        "page_content": page_content,
        "media_images": media_images,
        "media_videos": media_videos,
        "updated_at": page.updated_at.isoformat() if page.updated_at else None,
    }


def _parse_positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if value is None:
        return None
    text = _sanitize_text(value)
    if not text:
        return None
    try:
        parsed = int(text)
    except ValueError:
        return None
    return parsed if parsed > 0 else None


def _upsert_project_detail_page(db: Session, payload: dict[str, Any]) -> ProjectDetailPage:
    page_id = _parse_positive_int(payload.get("id"))
    project_id = _parse_positive_int(payload.get("project_id"))
    if not project_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="project_id is required")

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    page = None
    if page_id:
        page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
        if not page:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")

    page_for_project = db.query(ProjectDetailPage).filter(ProjectDetailPage.project_id == project_id).first()
    if page is None and page_for_project is not None:
        page = page_for_project
    elif page is not None and page_for_project is not None and page_for_project.id != page.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This project already has a detail page",
        )

    if page is None:
        page = ProjectDetailPage(project_id=project_id, created_at=datetime.utcnow())
    else:
        page.project_id = project_id

    detail_payload = _build_project_detail_payload(payload, project)
    requested_slug = _sanitize_text(payload.get("route_slug"))
    if requested_slug:
        slug_source = requested_slug
    elif _sanitize_text(page.route_slug):
        slug_source = _sanitize_text(page.route_slug)
    else:
        slug_source = detail_payload["route_slug"]

    page.route_slug = _next_unique_project_route_slug(
        db,
        slug_source,
        exclude_page_id=page.id,
    )
    page.page_title = detail_payload["page_title"]
    page.page_subtitle = detail_payload["page_subtitle"]
    page.page_content = detail_payload["page_content"]
    page.media_images = detail_payload.get("media_images", [])
    page.media_videos = detail_payload.get("media_videos", [])
    page.updated_at = datetime.utcnow()
    flag_modified(page, 'media_images')
    flag_modified(page, 'media_videos')
    db.add(page)
    db.flush()
    return page


def _sanitize_list_payload(payload: dict[str, Any]) -> dict[str, Any]:
    tags_raw = payload.get("tags")
    if isinstance(tags_raw, list):
        tags = ",".join(_sanitize_text(item) for item in tags_raw if _sanitize_text(item))
    else:
        tags = _sanitize_text(tags_raw)

    return {
        "title": _sanitize_text(payload.get("title", payload.get("label"))),
        "desc": _sanitize_text(
            payload.get("desc", payload.get("detail", payload.get("points_text", payload.get("value"))))
        ),
        "image_url": _sanitize_text(payload.get("image_url", payload.get("preview_image_url"))),
        "tags": tags,
        "sort_order": _sanitize_sort_order(payload.get("sort_order", payload.get("sortOrder"))),
    }


def _serialize_admin_list_item(item: ListItem) -> dict[str, Any]:
    return {
        "id": item.id,
        "category": item.category,
        "title": item.title,
        "desc": item.desc,
        "image_url": item.image_url,
        "tags": item.tags,
        "sort_order": item.sort_order,
    }


def _serialize_business_insight(item: ListItem, index: int) -> dict[str, Any]:
    fallback_kicker = f"INSIGHT {index + 1}"
    fallback_title = "商业洞察"
    fallback_body = "围绕真实业务场景持续沉淀可复用的软实力与方法论。"
    body = _sanitize_text(item.desc) or _sanitize_text(item.image_url) or fallback_body
    return {
        "id": item.id,
        "kicker": _sanitize_text(item.tags) or fallback_kicker,
        "title": _sanitize_text(item.title) or fallback_title,
        "body": body,
    }


def _list_items(db: Session, category: str) -> list[ListItem]:
    return (
        db.query(ListItem)
        .filter(ListItem.category == category)
        .order_by(ListItem.sort_order.asc(), ListItem.id.desc())
        .all()
    )


def _create_list_item(db: Session, category: str, payload: dict[str, Any]) -> ListItem:
    item = ListItem(category=category, **_sanitize_list_payload(payload))
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _upsert_list_item(db: Session, category: str, payload: dict[str, Any]) -> ListItem:
    item_id = payload.get("id")
    if isinstance(item_id, int) and item_id > 0:
        item = (
            db.query(ListItem)
            .filter(ListItem.id == item_id, ListItem.category == category)
            .first()
        )
        if item:
            updates = _sanitize_list_payload(payload)
            item.title = updates["title"]
            item.desc = updates["desc"]
            item.image_url = updates["image_url"]
            item.tags = updates["tags"]
            item.sort_order = updates["sort_order"]
            db.add(item)
            db.flush()
            return item

    item = ListItem(category=category, **_sanitize_list_payload(payload))
    db.add(item)
    db.flush()
    return item


def _batch_upsert_list_items(db: Session, category: str, payload: list[dict[str, Any]]) -> int:
    count = 0
    for row in payload:
        if not isinstance(row, dict):
            continue
        _upsert_list_item(db, category, row)
        count += 1
    db.commit()
    return count


def _serialize_lead(lead: Lead) -> dict[str, Any]:
    return {
        "id": lead.id,
        "name": lead.name,
        "email": lead.email,
        "message": lead.message,
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
    }


def _ensure_admin_account(db: Session) -> Admin:
    admin = db.query(Admin).order_by(Admin.id.asc()).first()
    if admin:
        if not str(admin.username or "").strip():
            admin.username = (ADMIN_USERNAME or "admin").strip() or "admin"
            db.add(admin)
            db.commit()
            db.refresh(admin)
        return admin

    username = (ADMIN_USERNAME or "admin").strip() or "admin"
    password = (ADMIN_PASSWORD or "admin123").strip() or "admin123"
    admin = Admin(username=username, password_hash=hash_password(password))
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def _get_admin_by_username(db: Session, username: str) -> Admin | None:
    cleaned = str(username or "").strip()
    if not cleaned:
        return None
    return db.query(Admin).filter(Admin.username == cleaned).first()


def _verify_admin_password_input(plain_password: str, stored_secret: str) -> tuple[bool, bool]:
    candidate = str(plain_password or "").strip()
    stored = str(stored_secret or "")
    if not candidate or not stored:
        return False, False

    try:
        return verify_password(candidate, stored), False
    except UnknownHashError:
        legacy_candidates = [stored]
        if stored.startswith("\x7f"):
            legacy_candidates.append(stored[1:])
        matched = any(
            secrets.compare_digest(candidate, legacy_value)
            for legacy_value in legacy_candidates
            if legacy_value
        )
        return matched, matched


def _set_admin_password(db: Session, admin: Admin, password: str) -> Admin:
    admin.password_hash = hash_password(str(password or "").strip())
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def _authenticate_admin(db: Session, username: str, password: str) -> Admin | None:
    _ensure_admin_account(db)
    admin = _get_admin_by_username(db, username)
    if not admin:
        return None

    is_valid, needs_upgrade = _verify_admin_password_input(password, admin.password_hash)
    if not is_valid:
        return None

    if needs_upgrade:
        admin = _set_admin_password(db, admin, password)
    return admin


def get_current_admin(
    authorization: Annotated[str | None, Header()] = None,
    db: Session = Depends(get_db),
) -> Admin:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header",
        )

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication scheme")

    payload = decode_access_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    subject = str(payload.get("sub") or "").strip()
    if not subject:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")

    admin = _get_admin_by_username(db, subject)
    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin account not found")
    return admin


AdminAuth = Annotated[Admin, Depends(get_current_admin)]


def _serve_html(filename: str) -> FileResponse:
    return FileResponse(
        STATIC_DIR / filename,
        media_type="text/html; charset=utf-8",
        headers=NO_CACHE_HEADERS,
    )


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return _serve_html("index.html")


@app.get("/admin", include_in_schema=False)
@app.get("/login", include_in_schema=False)
def serve_admin() -> FileResponse:
    return _serve_html("admin.html")


@app.get("/test_login.html", include_in_schema=False)
def serve_test_login() -> FileResponse:
    return _serve_html("test_login.html")


@app.get("/project.html", include_in_schema=False)
def serve_project_legacy_page() -> FileResponse:
    return _serve_html("project.html")


@app.get("/projects/{route_slug}", include_in_schema=False)
def serve_project_route(route_slug: str) -> FileResponse:
    _ = route_slug
    return _serve_html("project.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.options("/api/login", include_in_schema=False)
def login_options() -> None:
    """CORS 预检：对 OPTIONS /api/login 直接返回 200，避免 400。"""
    return None


@app.post("/api/login")
def login(payload: AdminLoginPayload, db: Session = Depends(get_db)) -> dict[str, Any]:
    username = payload.username.strip()
    password = payload.password.strip()

    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username and password are required",
        )

    admin = _authenticate_admin(db, username, password)
    if admin:
        return {
            "access_token": create_access_token(
                subject=admin.username,
                expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
            ),
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password",
    )


@app.post("/api/admin/password")
def admin_change_password(
    payload: AdminPasswordChangePayload,
    current_admin: AdminAuth,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    current_password = payload.current_password.strip()
    new_password = payload.new_password.strip()
    admin = _get_admin_by_username(db, current_admin.username)

    if not admin:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin account not found")

    matches_current, _ = _verify_admin_password_input(current_password, admin.password_hash)
    if not matches_current:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")

    same_as_old, _ = _verify_admin_password_input(new_password, admin.password_hash)
    if same_as_old:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password",
        )

    _set_admin_password(db, admin, new_password)
    return {
        "status": "ok",
        "message": "Password updated successfully",
    }


@app.post("/api/admin/upload")
def upload_image(
    _: AdminAuth,
    file: UploadFile = File(...),
) -> dict[str, str]:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文件名不能为空")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in UPLOAD_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件格式不支持: {ext or 'unknown'}",
        )

    content_type = (file.content_type or "").strip().lower()
    if content_type and content_type not in UPLOAD_CONTENT_TYPES and content_type != "application/octet-stream":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Content-Type 不支持: {content_type}",
        )

    # 判断是视频还是图片
    is_video = ext in {".mp4", ".webm", ".mov", ".avi", ".mkv"}
    max_size = MAX_VIDEO_UPLOAD_BYTES if is_video else MAX_UPLOAD_BYTES
    file_type = "视频" if is_video else "图片"

    safe_name = f"{uuid.uuid4().hex}{ext}"
    target_path = UPLOADS_DIR / safe_name
    written = 0
    chunk_size = 1024 * 1024

    try:
        with target_path.open("wb") as buffer:
            while True:
                chunk = file.file.read(chunk_size)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_size:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"{file_type}过大，最大支持 {max_size // (1024 * 1024)}MB",
                    )
                buffer.write(chunk)
    except HTTPException:
        target_path.unlink(missing_ok=True)
        raise
    except OSError as exc:
        target_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"写入文件失败: {exc}",
        ) from exc
    finally:
        try:
            file.file.close()
        except Exception:
            pass

    return {
        "url": f"/uploads/{safe_name}",
        "type": "video" if is_video else "image",
    }


@app.get("/api/config/{config_key}")
def get_config(config_key: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    key = _require_config_key(config_key)
    if key == "resume":
        return _get_resume_value(db)
    if key == "hero":
        return _get_hero_value(db)
    if key == "blocks":
        return _get_blocks_value(db)
    return _get_config_value(db, key)


@app.get("/api/admin/hero")
def admin_get_hero(_: AdminAuth, db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_hero_value(db)


@app.get("/api/admin/resume")
def admin_get_resume(_: AdminAuth, db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_resume_value(db)


@app.get("/api/admin/resume/full")
def admin_get_resume_full(_: AdminAuth, db: Session = Depends(get_db)) -> dict[str, Any]:
    projects = db.query(Project).order_by(Project.sort_order.asc(), Project.id.desc()).all()
    detail_map = _project_detail_map(db)
    practices = _list_items(db, "timeline")
    serialized_practices = [_serialize_admin_list_item(item) for item in practices]
    return {
        "resume": _get_resume_value(db),
        "projects": [
            _serialize_project(
                project,
                detail_map.get(project.id) if isinstance(project.id, int) else None,
            )
            for project in projects
        ],
        "practices": serialized_practices,
        "timeline": serialized_practices,
    }


@app.post("/api/admin/resume")
def admin_create_resume(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    existing = db.query(AppConfig).filter(AppConfig.key == "resume").first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Resume already exists")

    normalized = _normalize_resume_payload(payload)
    _upsert_config(db, "resume", normalized)
    return {"status": "ok", "data": normalized}


@app.put("/api/admin/resume")
def admin_update_resume(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    normalized = _normalize_resume_payload(payload)
    _upsert_config(db, "resume", normalized)
    return {"status": "ok", "data": normalized}


@app.put("/api/admin/resume/full")
def admin_update_resume_full(
    _: AdminAuth,
    payload: AdminResumeFullPayload = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    normalized_resume = _normalize_resume_payload(payload.resume)
    cfg = db.query(AppConfig).filter(AppConfig.key == "resume").first()
    if not cfg:
        db.add(AppConfig(key="resume", value=normalized_resume))
    else:
        cfg.value = normalized_resume

    fields_set = set(getattr(payload, "model_fields_set", set()) or set())

    project_count = 0
    if "projects" in fields_set:
        synced_project_ids: set[int] = set()
        for row in payload.projects:
            if not isinstance(row, dict):
                continue
            project = _upsert_project(db, row)
            _ensure_project_detail_page(db, project, row, commit=False)
            if isinstance(project.id, int):
                synced_project_ids.add(project.id)
            project_count += 1
        if synced_project_ids:
            db.query(ProjectDetailPage).filter(
                ~ProjectDetailPage.project_id.in_(tuple(synced_project_ids))
            ).delete(synchronize_session=False)
            db.query(Project).filter(~Project.id.in_(tuple(synced_project_ids))).delete(synchronize_session=False)
        else:
            db.query(ProjectDetailPage).delete(synchronize_session=False)
            db.query(Project).delete(synchronize_session=False)

    practice_count = 0
    timeline_sync_enabled = "practices" in fields_set or "timeline" in fields_set
    if timeline_sync_enabled:
        practice_rows = payload.practices if "practices" in fields_set else payload.timeline
        synced_timeline_ids: set[int] = set()
        for row in practice_rows:
            if not isinstance(row, dict):
                continue
            item = _upsert_list_item(db, "timeline", row)
            if isinstance(item.id, int):
                synced_timeline_ids.add(item.id)
            practice_count += 1
        timeline_query = db.query(ListItem).filter(ListItem.category == "timeline")
        if synced_timeline_ids:
            timeline_query.filter(~ListItem.id.in_(tuple(synced_timeline_ids))).delete(synchronize_session=False)
        else:
            timeline_query.delete(synchronize_session=False)

    db.commit()
    return {
        "status": "ok",
        "resume": normalized_resume,
        "projects_count": project_count,
        "practices_count": practice_count,
    }


@app.delete("/api/admin/resume")
def admin_delete_resume(_: AdminAuth, db: Session = Depends(get_db)) -> dict[str, Any]:
    config = db.query(AppConfig).filter(AppConfig.key == "resume").first()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    db.delete(config)
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/blocks")
def admin_get_blocks(_: AdminAuth, db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_blocks_value(db)


@app.put("/api/admin/{config_key}")
def update_config(
    config_key: str,
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    key = _require_config_key(config_key)
    _upsert_config(db, key, _normalize_config_payload(key, payload))
    return {"status": "ok"}


@app.post("/api/admin/projects")
def create_project(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = Project(**_sanitize_project_payload(payload))
    db.add(project)
    db.commit()
    db.refresh(project)
    detail_page = _ensure_project_detail_page(db, project, payload, commit=True)
    return _serialize_project(project, detail_page)


@app.get("/api/admin/projects")
def admin_get_projects(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    _ensure_all_project_detail_pages(db)
    projects = db.query(Project).order_by(Project.sort_order.asc(), Project.id.desc()).all()
    detail_map = _project_detail_map(db)

    serialized: list[dict[str, Any]] = []
    for project in projects:
        detail_page = detail_map.get(project.id) if isinstance(project.id, int) else None
        serialized.append(_serialize_project(project, detail_page))
    return serialized


@app.put("/api/admin/projects/batch")
def batch_update_projects(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = 0
    touched_projects: list[tuple[Project, dict[str, Any]]] = []

    for row in payload:
        if not isinstance(row, dict):
            continue
        item_id = _parse_positive_int(row.get("id"))
        data = _sanitize_project_payload(row)

        if item_id:
            project = db.query(Project).filter(Project.id == item_id).first()
            if project:
                for key, value in data.items():
                    setattr(project, key, value)
                db.add(project)
                touched_projects.append((project, row))
                count += 1
                continue

        project = Project(**data)
        db.add(project)
        db.flush()
        touched_projects.append((project, row))
        count += 1

    for project, row in touched_projects:
        _ensure_project_detail_page(db, project, row, commit=False)

    db.commit()
    return {"status": "ok", "count": count}


@app.get("/api/projects")
def get_projects(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    _ensure_all_project_detail_pages(db)
    projects = db.query(Project).order_by(Project.sort_order.asc(), Project.id.desc()).all()
    detail_map = _project_detail_map(db)

    serialized: list[dict[str, Any]] = []
    for project in projects:
        detail_page = detail_map.get(project.id) if isinstance(project.id, int) else None
        serialized.append(_serialize_project(project, detail_page))
    return serialized


@app.get("/api/projects/{pid}", response_model=None)
def get_project_by_id(pid: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == pid).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")
    return project


@app.delete("/api/admin/projects/{pid}")
def delete_project(
    pid: int,
    _: AdminAuth,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.query(ProjectDetailPage).filter(ProjectDetailPage.project_id == pid).delete(synchronize_session=False)
    db.query(Project).filter(Project.id == pid).delete()
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/project-pages")
def admin_get_project_pages(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    _ensure_all_project_detail_pages(db)
    pages = (
        db.query(ProjectDetailPage)
        .order_by(ProjectDetailPage.updated_at.desc(), ProjectDetailPage.id.desc())
        .all()
    )
    projects = db.query(Project).all()
    project_map = {project.id: project for project in projects if isinstance(project.id, int)}

    return [
        _serialize_project_page(page, project_map.get(page.project_id))
        for page in pages
    ]


@app.post("/api/admin/project-pages")
def admin_create_project_page(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    page = _upsert_project_detail_page(db, payload)
    db.commit()
    db.refresh(page)

    project = db.query(Project).filter(Project.id == page.project_id).first()
    return _serialize_project_page(page, project)


@app.put("/api/admin/project-pages/batch")
def admin_batch_project_pages(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = 0
    for row in payload:
        if not isinstance(row, dict):
            continue
        _upsert_project_detail_page(db, row)
        count += 1

    db.commit()
    return {"status": "ok", "count": count}


@app.delete("/api/admin/project-pages/{page_id}")
def admin_delete_project_page(
    page_id: int,
    _: AdminAuth,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")
    
    # 保存project_id用于后续删除
    project_id = page.project_id
    
    # 先删除详情页
    db.delete(page)
    db.flush()
    
    # 再删除关联的项目，防止自动重建详情页
    if project_id:
        project = db.query(Project).filter(Project.id == project_id).first()
        if project:
            db.delete(project)
    
    db.commit()
    return {"status": "deleted"}


@app.post("/api/admin/project-pages/{page_id}/media")
def admin_add_project_page_media(
    page_id: int,
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """添加图片或视频到项目详情页"""
    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")
    
    media_type = payload.get("type")  # "image" or "video"
    media_url = _sanitize_text(payload.get("url"))
    
    if not media_url:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="URL is required")
    
    if media_type == "image":
        images = list(page.media_images) if page.media_images else []
        if media_url not in images:
            images.append(media_url)
        # 创建新列表对象以触发更新
        page.media_images = list(images)
        flag_modified(page, 'media_images')
    elif media_type == "video":
        videos = list(page.media_videos) if page.media_videos else []
        if media_url not in videos:
            videos.append(media_url)
        # 创建新列表对象以触发更新
        page.media_videos = list(videos)
        flag_modified(page, 'media_videos')
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media type")
    
    page.updated_at = datetime.utcnow()
    db.add(page)
    db.commit()
    
    # 重新查询以确保获取最新数据
    db.expire_all()
    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
    
    project = db.query(Project).filter(Project.id == page.project_id).first()
    return _serialize_project_page(page, project)


@app.delete("/api/admin/project-pages/{page_id}/media")
def admin_remove_project_page_media(
    page_id: int,
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """从项目详情页删除图片或视频"""
    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")
    
    media_type = payload.get("type")  # "image" or "video"
    media_url = _sanitize_text(payload.get("url"))
    
    if not media_url:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="URL is required")
    
    if media_type == "image":
        images = list(page.media_images) if page.media_images else []
        if media_url in images:
            images.remove(media_url)
            # 创建新列表对象以触发更新
            page.media_images = list(images)
            flag_modified(page, 'media_images')
    elif media_type == "video":
        videos = list(page.media_videos) if page.media_videos else []
        if media_url in videos:
            videos.remove(media_url)
            # 创建新列表对象以触发更新
            page.media_videos = list(videos)
            flag_modified(page, 'media_videos')
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media type")
    
    page.updated_at = datetime.utcnow()
    db.add(page)
    db.commit()
    
    # 重新查询以确保获取最新数据
    db.expire_all()
    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.id == page_id).first()
    
    project = db.query(Project).filter(Project.id == page.project_id).first()
    return _serialize_project_page(page, project)


@app.get("/api/project-pages")
def get_project_pages(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    pages = (
        db.query(ProjectDetailPage)
        .order_by(ProjectDetailPage.updated_at.desc(), ProjectDetailPage.id.desc())
        .all()
    )
    projects = db.query(Project).all()
    project_map = {project.id: project for project in projects if isinstance(project.id, int)}

    return [
        _serialize_project_page(page, project_map.get(page.project_id))
        for page in pages
    ]


@app.get("/api/project-pages/by-project/{project_id}")
def get_project_page_by_project(project_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.project_id == project_id).first()
    if not page:
        fallback_payload = _build_project_detail_payload({}, project)
        page = ProjectDetailPage(
            project_id=project_id,
            route_slug="",
            page_title=fallback_payload["page_title"],
            page_subtitle=fallback_payload["page_subtitle"],
            page_content=fallback_payload["page_content"],
            updated_at=datetime.utcnow(),
        )
    return _serialize_project_page(page, project)


@app.get("/api/project-pages/{route_slug}")
def get_project_page_by_route(route_slug: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    normalized_slug = _sanitize_text(route_slug)
    if not normalized_slug:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")

    page = db.query(ProjectDetailPage).filter(ProjectDetailPage.route_slug == normalized_slug).first()
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project detail page not found")

    project = db.query(Project).filter(Project.id == page.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return _serialize_project_page(page, project)


@app.get("/api/admin/stack")
def admin_get_stack(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_serialize_admin_list_item(item) for item in _list_items(db, "stack")]


@app.post("/api/admin/stack")
def admin_create_stack(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = _create_list_item(db, "stack", payload)
    return _serialize_admin_list_item(item)


@app.put("/api/admin/stack/batch")
def admin_batch_stack(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = _batch_upsert_list_items(db, "stack", payload)
    return {"status": "ok", "count": count}


@app.delete("/api/admin/stack/{item_id}")
def admin_delete_stack(item_id: int, _: AdminAuth, db: Session = Depends(get_db)) -> dict[str, str]:
    db.query(ListItem).filter(ListItem.id == item_id, ListItem.category == "stack").delete()
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/knowledge")
def admin_get_knowledge(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_serialize_admin_list_item(item) for item in _list_items(db, "knowledge")]


@app.post("/api/admin/knowledge")
def admin_create_knowledge(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = _create_list_item(db, "knowledge", payload)
    return _serialize_admin_list_item(item)


@app.put("/api/admin/knowledge/batch")
def admin_batch_knowledge(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = _batch_upsert_list_items(db, "knowledge", payload)
    return {"status": "ok", "count": count}


@app.delete("/api/admin/knowledge/{item_id}")
def admin_delete_knowledge(item_id: int, _: AdminAuth, db: Session = Depends(get_db)) -> dict[str, str]:
    db.query(ListItem).filter(ListItem.id == item_id, ListItem.category == "knowledge").delete()
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/timeline")
def admin_get_timeline(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_serialize_admin_list_item(item) for item in _list_items(db, "timeline")]


@app.post("/api/admin/timeline")
def admin_create_timeline(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = _create_list_item(db, "timeline", payload)
    return _serialize_admin_list_item(item)


@app.put("/api/admin/timeline/batch")
def admin_batch_timeline(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = _batch_upsert_list_items(db, "timeline", payload)
    return {"status": "ok", "count": count}


@app.delete("/api/admin/timeline/{item_id}")
def admin_delete_timeline(item_id: int, _: AdminAuth, db: Session = Depends(get_db)) -> dict[str, str]:
    db.query(ListItem).filter(ListItem.id == item_id, ListItem.category == "timeline").delete()
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/business")
@app.get("/api/admin/business-insights")
def admin_get_business(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_serialize_admin_list_item(item) for item in _list_items(db, BUSINESS_INSIGHT_CATEGORY)]


@app.post("/api/admin/business")
@app.post("/api/admin/business-insights")
def admin_create_business(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = _create_list_item(db, BUSINESS_INSIGHT_CATEGORY, payload)
    return _serialize_admin_list_item(item)


@app.put("/api/admin/business/batch")
@app.put("/api/admin/business-insights/batch")
def admin_batch_business(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = _batch_upsert_list_items(db, BUSINESS_INSIGHT_CATEGORY, payload)
    return {"status": "ok", "count": count}


@app.delete("/api/admin/business/{item_id}")
@app.delete("/api/admin/business-insights/{item_id}")
def admin_delete_business(item_id: int, _: AdminAuth, db: Session = Depends(get_db)) -> dict[str, str]:
    db.query(ListItem).filter(ListItem.id == item_id, ListItem.category == BUSINESS_INSIGHT_CATEGORY).delete()
    db.commit()
    return {"status": "deleted"}


@app.get("/api/admin/connect")
def admin_get_connect(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_serialize_admin_list_item(item) for item in _list_items(db, "connect")]


@app.post("/api/admin/connect")
def admin_create_connect(
    _: AdminAuth,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    item = _create_list_item(db, "connect", payload)
    return _serialize_admin_list_item(item)


@app.put("/api/admin/connect/batch")
def admin_batch_connect(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = _batch_upsert_list_items(db, "connect", payload)
    return {"status": "ok", "count": count}


@app.delete("/api/admin/connect/{item_id}")
def admin_delete_connect(item_id: int, _: AdminAuth, db: Session = Depends(get_db)) -> dict[str, str]:
    db.query(ListItem).filter(ListItem.id == item_id, ListItem.category == "connect").delete()
    db.commit()
    return {"status": "deleted"}


@app.put("/api/admin/leads/batch")
def admin_batch_leads(
    _: AdminAuth,
    payload: list[dict[str, Any]] = Body(...),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    count = 0
    for row in payload:
        if not isinstance(row, dict):
            continue
        lead_id = row.get("id")
        if not isinstance(lead_id, int) or lead_id <= 0:
            continue

        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if not lead:
            continue

        if "name" in row:
            lead.name = _sanitize_text(row.get("name"))
        if "email" in row:
            lead.email = _sanitize_text(row.get("email"))
        if "message" in row:
            lead.message = _sanitize_text(row.get("message"))
        db.add(lead)
        count += 1

    db.commit()
    return {"status": "ok", "count": count}


@app.get("/api/hero")
def get_hero(db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_hero_value(db)


@app.get("/api/resume")
def get_resume(db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_resume_value(db)


@app.get("/api/blocks")
def get_blocks(db: Session = Depends(get_db)) -> dict[str, Any]:
    return _get_blocks_value(db)


@app.get("/api/stack")
def get_stack(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = _list_items(db, "stack")
    return [
        {
            "id": item.id,
            "title": item.title,
            "points_text": item.desc,
            "tags": item.tags,
            "sort_order": item.sort_order,
        }
        for item in items
    ]


@app.get("/api/knowledge")
def get_knowledge(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = _list_items(db, "knowledge")
    return [
        {
            "id": item.id,
            "category": (item.tags or "").strip() or "技术学习笔记",
            "title": item.title,
            "detail": item.desc,
            "content": item.image_url or item.desc,
            "sort_order": item.sort_order,
        }
        for item in items
    ]


@app.get("/api/timeline")
def get_timeline(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = _list_items(db, "timeline")
    return [
        {
            "id": item.id,
            "year": _extract_year(item.title),
            "category": (item.tags or "").strip() or str(_extract_year(item.title)),
            "title": item.title,
            "detail": item.desc,
            "extra_detail": item.image_url,
            "sort_order": item.sort_order,
        }
        for item in items
    ]


@app.get("/api/business")
@app.get("/api/business-insights")
def get_business_insights(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = _list_items(db, BUSINESS_INSIGHT_CATEGORY)
    return [_serialize_business_insight(item, idx) for idx, item in enumerate(items)]


@app.get("/api/connect")
def get_connect(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = _list_items(db, "connect")
    return [
        {
            "id": item.id,
            "label": item.title or "Info",
            "value": item.desc or item.image_url,
        }
        for item in items
    ]


async def _submit_message_request(
    request: Request,
    payload: MessageRequest,
    db: Session,
) -> dict[str, Any]:
    lead = _save_message_lead(request, payload, db)
    bark_sent, bark_error = await _send_bark_notification(payload)

    response = {
        "status": "ok",
        "id": lead.id,
        "bark_sent": bark_sent,
        "message": "\u7559\u8a00\u5df2\u53d1\u9001\uff0c\u6211\u4f1a\u5c3d\u5feb\u56de\u590d\u3002",
    }
    if bark_error and str(settings.environment or "").lower() != "prod":
        response["bark_error"] = bark_error
    return response


@app.post("/api/messages")
@limiter.limit(settings.rate_limit_public)
async def create_message(
    request: Request,
    payload: MessageRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return await _submit_message_request(request, payload, db)


@app.post("/api/contact")
@limiter.limit(settings.rate_limit_public)
async def create_contact(
    request: Request,
    payload: MessageRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return await _submit_message_request(request, payload, db)


@app.get("/api/admin/leads")
def admin_get_leads(_: AdminAuth, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    leads = db.query(Lead).order_by(Lead.id.desc()).all()
    return [_serialize_lead(lead) for lead in leads]


@app.delete("/api/admin/leads/{lead_id}")
def admin_delete_lead(
    lead_id: int,
    _: AdminAuth,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.query(Lead).filter(Lead.id == lead_id).delete()
    db.commit()
    return {"status": "deleted"}


@app.post("/api/chat/stream")
@limiter.limit(settings.rate_limit_chat)
async def chat_stream(request: Request, payload: dict[str, Any] = Body(...), db: Session = Depends(get_db)) -> StreamingResponse:
    """Stream chat response using LLM service with portfolio context"""
    from portfolio_app.services.llm_service import stream_answer
    
    user_text = _sanitize_text(payload.get("message"))
    if not user_text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="message is required")

    # Fetch context from database
    projects = db.query(Project).all()
    knowledge_items = db.query(ListItem).filter(ListItem.category == "knowledge").all()
    timeline_items = db.query(ListItem).filter(ListItem.category == "timeline").all()

    # Convert to dicts for LLM service
    projects_data = [
        {
            "title": p.title,
            "summary": p.summary,
            "page_content": p.page_content,
        }
        for p in projects
    ]
    
    knowledge_data = [
        {
            "title": k.title,
            "content": k.desc or k.image_url,
        }
        for k in knowledge_items
    ]
    
    timeline_data = [
        {
            "title": t.title,
            "detail": t.desc,
        }
        for t in timeline_items
    ]

    async def event_stream():
        try:
            async for delta in stream_answer(
                user_text,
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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("portfolio_app.main:app", host="127.0.0.1", port=8000, reload=False)
