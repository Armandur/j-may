from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "production"] = "development"
    session_secret: str = "byt-detta-i-prod-tack"
    database_path: Path = Path("./data/james_may.db")
    uploads_path: Path = Path("./data/uploads")

    anthropic_api_key: str | None = None
    claude_model: str = "claude-haiku-4-5"

    log_level: str = "INFO"
    sentry_dsn: str | None = None

    initial_admin_username: str | None = None
    initial_admin_password: str | None = None

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"

    def ensure_dirs(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.uploads_path.mkdir(parents=True, exist_ok=True)


settings = Settings()
