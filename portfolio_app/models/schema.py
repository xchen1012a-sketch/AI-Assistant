from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, String, Text
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Admin(SQLModel, table=True):
    __tablename__ = "admins"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(
        sa_column=Column(String(64), unique=True, index=True, nullable=False)
    )
    password_hash: str = Field(sa_column=Column(String(255), nullable=False))
    created_at: datetime = Field(default_factory=utc_now, nullable=False)


class Project(SQLModel, table=True):
    __tablename__ = "projects"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(sa_column=Column(String(160), nullable=False))
    summary: str = Field(sa_column=Column(String(500), nullable=False))
    details: str = Field(sa_column=Column(Text, nullable=False))
    tags: str = Field(default="", sa_column=Column(String(255), nullable=False))
    link: str = Field(default="#projects", sa_column=Column(String(500), nullable=False))
    preview_image_url: str = Field(default="", sa_column=Column(String(1000), nullable=False))
    preview_alt: str = Field(default="", sa_column=Column(String(255), nullable=False))
    is_featured: bool = Field(default=False, nullable=False)
    is_published: bool = Field(default=True, nullable=False)
    sort_order: int = Field(default=0, index=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class Lead(SQLModel, table=True):
    __tablename__ = "leads"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(sa_column=Column(String(100), nullable=False))
    email: str = Field(sa_column=Column(String(255), nullable=False))
    message: str = Field(sa_column=Column(Text, nullable=False))
    ip_hash: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    created_at: datetime = Field(default_factory=utc_now, nullable=False)


class KnowledgeDoc(SQLModel, table=True):
    __tablename__ = "knowledge_docs"

    id: Optional[int] = Field(default=None, primary_key=True)
    category: str = Field(default="技术学习笔记", sa_column=Column(String(80), nullable=False))
    title: str = Field(sa_column=Column(String(200), nullable=False))
    detail: str = Field(default="", sa_column=Column(String(500), nullable=False))
    content: str = Field(sa_column=Column(Text, nullable=False))
    sort_order: int = Field(default=0, index=True, nullable=False)
    priority: int = Field(default=100, index=True, nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class TimelineItem(SQLModel, table=True):
    __tablename__ = "timeline_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    year: int = Field(index=True, nullable=False)
    title: str = Field(sa_column=Column(String(200), nullable=False))
    detail: str = Field(sa_column=Column(Text, nullable=False))
    extra_detail: str = Field(default="", sa_column=Column(Text, nullable=False))
    sort_order: int = Field(default=0, index=True, nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class HeroProfile(SQLModel, table=True):
    __tablename__ = "hero_profiles"

    id: Optional[int] = Field(default=None, primary_key=True)
    nav_brand: str = Field(sa_column=Column(String(120), nullable=False))
    heading: str = Field(sa_column=Column(String(220), nullable=False))
    subtitle: str = Field(sa_column=Column(String(220), nullable=False))
    intro_line_1: str = Field(sa_column=Column(String(320), nullable=False))
    intro_line_2: str = Field(sa_column=Column(String(320), nullable=False))
    avatar_text: str = Field(default="H", sa_column=Column(String(24), nullable=False))
    avatar_image_url: str = Field(default="", sa_column=Column(String(500), nullable=False))
    avatar_image_alt: str = Field(default="头像", sa_column=Column(String(120), nullable=False))
    quote_text: str = Field(sa_column=Column(String(320), nullable=False))
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class StackCard(SQLModel, table=True):
    __tablename__ = "stack_cards"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(sa_column=Column(String(200), nullable=False))
    points_text: str = Field(sa_column=Column(Text, nullable=False))
    column_span: int = Field(default=1, nullable=False)
    sort_order: int = Field(default=0, index=True, nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class ConnectItem(SQLModel, table=True):
    __tablename__ = "connect_items"

    id: Optional[int] = Field(default=None, primary_key=True)
    label: str = Field(sa_column=Column(String(80), nullable=False))
    value: str = Field(sa_column=Column(Text, nullable=False))
    sort_order: int = Field(default=0, index=True, nullable=False)
    is_active: bool = Field(default=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, nullable=False)


class LoginRequest(SQLModel):
    username: str
    password: str


class PasswordChangeRequest(SQLModel):
    current_password: str = Field(min_length=1, max_length=255)
    new_password: str = Field(min_length=8, max_length=255)


class TokenResponse(SQLModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ProjectCreate(SQLModel):
    title: str
    summary: str
    details: str
    tags: str = ""
    link: str = "#projects"
    preview_image_url: str = ""
    preview_alt: str = ""
    is_featured: bool = False
    is_published: bool = True
    sort_order: int = 0


class ProjectUpdate(SQLModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    details: Optional[str] = None
    tags: Optional[str] = None
    link: Optional[str] = None
    preview_image_url: Optional[str] = None
    preview_alt: Optional[str] = None
    is_featured: Optional[bool] = None
    is_published: Optional[bool] = None
    sort_order: Optional[int] = None


class ProjectRead(SQLModel):
    id: int
    title: str
    summary: str
    details: str
    tags: str
    link: str
    preview_image_url: str
    preview_alt: str
    is_featured: bool
    is_published: bool
    sort_order: int
    updated_at: datetime


class LeadCreate(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    message: str = Field(min_length=1, max_length=2000)


class LeadUpdate(SQLModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[str] = Field(default=None, min_length=3, max_length=255)
    message: Optional[str] = Field(default=None, min_length=1, max_length=2000)


class LeadRead(SQLModel):
    id: int
    name: str
    email: str
    message: str
    ip_hash: str
    created_at: datetime


class KnowledgeCreate(SQLModel):
    category: str = "技术学习笔记"
    title: str
    detail: str = ""
    content: str
    sort_order: int = 0
    priority: int = 100
    is_active: bool = True


class KnowledgeUpdate(SQLModel):
    category: Optional[str] = None
    title: Optional[str] = None
    detail: Optional[str] = None
    content: Optional[str] = None
    sort_order: Optional[int] = None
    priority: Optional[int] = None
    is_active: Optional[bool] = None


class KnowledgeRead(SQLModel):
    id: int
    category: str
    title: str
    detail: str
    content: str
    sort_order: int
    priority: int
    is_active: bool
    updated_at: datetime


class TimelineCreate(SQLModel):
    year: int
    title: str
    detail: str
    extra_detail: str = ""
    sort_order: int = 0
    is_active: bool = True


class TimelineUpdate(SQLModel):
    year: Optional[int] = None
    title: Optional[str] = None
    detail: Optional[str] = None
    extra_detail: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class TimelineRead(SQLModel):
    id: int
    year: int
    title: str
    detail: str
    extra_detail: str
    sort_order: int
    is_active: bool
    updated_at: datetime


class HeroProfileCreate(SQLModel):
    nav_brand: str = Field(min_length=1, max_length=120)
    heading: str = Field(min_length=1, max_length=220)
    subtitle: str = Field(min_length=1, max_length=220)
    intro_line_1: str = Field(min_length=1, max_length=320)
    intro_line_2: str = Field(min_length=1, max_length=320)
    avatar_text: str = Field(default="H", min_length=1, max_length=24)
    avatar_image_url: str = Field(default="", max_length=500)
    avatar_image_alt: str = Field(default="头像", min_length=1, max_length=120)
    quote_text: str = Field(min_length=1, max_length=320)


class HeroProfileUpdate(SQLModel):
    nav_brand: Optional[str] = None
    heading: Optional[str] = None
    subtitle: Optional[str] = None
    intro_line_1: Optional[str] = None
    intro_line_2: Optional[str] = None
    avatar_text: Optional[str] = None
    avatar_image_url: Optional[str] = None
    avatar_image_alt: Optional[str] = None
    quote_text: Optional[str] = None


class HeroProfileRead(SQLModel):
    id: int
    nav_brand: str
    heading: str
    subtitle: str
    intro_line_1: str
    intro_line_2: str
    avatar_text: str
    avatar_image_url: str
    avatar_image_alt: str
    quote_text: str
    updated_at: datetime


class StackCardCreate(SQLModel):
    title: str
    points_text: str
    column_span: int = 1
    sort_order: int = 0
    is_active: bool = True


class StackCardUpdate(SQLModel):
    title: Optional[str] = None
    points_text: Optional[str] = None
    column_span: Optional[int] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class StackCardRead(SQLModel):
    id: int
    title: str
    points_text: str
    column_span: int
    sort_order: int
    is_active: bool
    updated_at: datetime


class ConnectItemCreate(SQLModel):
    label: str
    value: str
    sort_order: int = 0
    is_active: bool = True


class ConnectItemUpdate(SQLModel):
    label: Optional[str] = None
    value: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class ConnectItemRead(SQLModel):
    id: int
    label: str
    value: str
    sort_order: int
    is_active: bool
    updated_at: datetime


class ChatRequest(SQLModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[str] = None


class StatusResponse(SQLModel):
    status: str
    id: Optional[int] = None
    message: Optional[str] = None
