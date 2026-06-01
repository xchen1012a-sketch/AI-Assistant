from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = "AIGC Engineer Portfolio"
    environment: str = "dev"

    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    admin_username: str = "admin"
    admin_password: str = "admin123"
    admin_token: str = "ah-hua-super-secret-token"

    # If empty, database file defaults to portfolio_app/portfolio.db
    database_url: str = ""

    rate_limit_public: str = "20/minute"
    rate_limit_chat: str = "30/minute"

    bark_key: str = ""
    bark_base_url: str = "https://api.day.app"
    bark_timeout_seconds: float = 10.0

    cors_origins: str = "*"
    log_level: str = "info"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def package_root(self) -> Path:
        return Path(__file__).resolve().parents[1]
    
    @property
    def database_url_resolved(self) -> str:
        """Get resolved database URL, defaulting to SQLite in portfolio_app directory"""
        if self.database_url:
            return self.database_url
        db_path = self.package_root / "portfolio.db"
        return f"sqlite:///{db_path}"


settings = Settings()
