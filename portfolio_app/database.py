from datetime import datetime
from pathlib import Path
import json

from sqlalchemy import JSON, Column, DateTime, Integer, String, Text, create_engine, text, TypeDecorator
from sqlalchemy.orm import declarative_base, sessionmaker


# 自定义 JSON 类型，确保在 SQLite 中正确序列化
class JSONEncodedList(TypeDecorator):
    """将 Python list 存储为 JSON 字符串"""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return '[]'
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)

    def process_result_value(self, value, dialect):
        if value is None:
            return []
        if isinstance(value, list):
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return []

# 1) SQLite engine and session factory
# Use absolute path to ensure database is always in portfolio_app directory
DB_PATH = Path(__file__).parent / "portfolio.db"
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# 2) Generic singleton config table (hero/resume/blocks...)
class AppConfig(Base):
    __tablename__ = "app_configs"

    key = Column(String, primary_key=True, index=True)
    value = Column(JSON, nullable=False)


# 3) Projects table
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, default="")
    summary = Column(Text, default="")
    tags = Column(Text, default="")
    page_content = Column(Text, default="")
    preview_image_url = Column(String, default="")
    metric_1_label = Column(String, default="")
    metric_1_value = Column(String, default="")
    metric_2_label = Column(String, default="")
    metric_2_value = Column(String, default="")
    metric_3_label = Column(String, default="")
    metric_3_value = Column(String, default="")
    sort_order = Column(Integer, default=0, nullable=False, index=True)


# 4) Project detail pages table
class ProjectDetailPage(Base):
    __tablename__ = "project_detail_pages"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, unique=True, index=True, nullable=False)
    route_slug = Column(String(180), unique=True, index=True, nullable=False, default="")
    page_title = Column(String(220), default="")
    page_subtitle = Column(Text, default="")
    page_content = Column(Text, default="")
    media_images = Column(JSONEncodedList, default=list)  # 存储图片URL列表
    media_videos = Column(JSONEncodedList, default=list)  # 存储视频URL列表
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# 5) Shared list-item table (stack/knowledge/timeline)
class ListItem(Base):
    __tablename__ = "list_items"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, index=True)
    title = Column(String, default="")
    desc = Column(Text, default="")
    image_url = Column(String, default="")
    tags = Column(Text, default="")
    sort_order = Column(Integer, default=0, nullable=False, index=True)


# 6) Leads table
class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, default="")
    email = Column(String, default="")
    message = Column(Text, default="")
    ip_hash = Column(String(128), default="", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# Create all tables automatically
Base.metadata.create_all(bind=engine)


def _migrate_sqlite_schema() -> None:
    if not SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
        return

    with engine.begin() as conn:
        # Migrate projects table
        project_columns = conn.execute(text("PRAGMA table_info(projects)")).fetchall()
        project_column_names = {str(col[1]) for col in project_columns}
        if project_columns and "tags" not in project_column_names:
            conn.execute(text("ALTER TABLE projects ADD COLUMN tags TEXT NOT NULL DEFAULT ''"))
        if project_columns and "sort_order" not in project_column_names:
            conn.execute(text("ALTER TABLE projects ADD COLUMN sort_order INTEGER NOT NULL DEFAULT 0"))

        # Migrate list_items table
        columns = conn.execute(text("PRAGMA table_info(list_items)")).fetchall()
        column_names = {str(col[1]) for col in columns}
        if columns and "tags" not in column_names:
            conn.execute(text("ALTER TABLE list_items ADD COLUMN tags TEXT NOT NULL DEFAULT ''"))
        if columns and "sort_order" not in column_names:
            conn.execute(text("ALTER TABLE list_items ADD COLUMN sort_order INTEGER NOT NULL DEFAULT 0"))
        
        # Migrate project_detail_pages table
        detail_columns = conn.execute(text("PRAGMA table_info(project_detail_pages)")).fetchall()
        detail_column_names = {str(col[1]) for col in detail_columns}
        if detail_columns:
            if "media_images" not in detail_column_names:
                conn.execute(text("ALTER TABLE project_detail_pages ADD COLUMN media_images TEXT DEFAULT '[]'"))
            if "media_videos" not in detail_column_names:
                conn.execute(text("ALTER TABLE project_detail_pages ADD COLUMN media_videos TEXT DEFAULT '[]'"))

        # Migrate leads table
        lead_columns = conn.execute(text("PRAGMA table_info(leads)")).fetchall()
        lead_column_names = {str(col[1]) for col in lead_columns}
        if lead_columns and "ip_hash" not in lead_column_names:
            conn.execute(text("ALTER TABLE leads ADD COLUMN ip_hash TEXT NOT NULL DEFAULT ''"))


_migrate_sqlite_schema()


# FastAPI dependency for DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
