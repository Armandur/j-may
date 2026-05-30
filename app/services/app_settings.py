"""Runtime-konfig via AppSetting med env-värden som fallback."""

from sqlmodel import Session, select

from app.config import settings
from app.db import engine
from app.models import AppSetting

KEY_API = "anthropic_api_key"
KEY_MODEL = "claude_model"


def get_value(key: str) -> str | None:
    with Session(engine) as session:
        row = session.exec(select(AppSetting).where(AppSetting.key == key)).first()
        return row.value if row and row.value else None


def set_value(key: str, value: str | None) -> None:
    with Session(engine) as session:
        row = session.exec(select(AppSetting).where(AppSetting.key == key)).first()
        if row:
            row.value = value
        else:
            row = AppSetting(key=key, value=value)
        session.add(row)
        session.commit()


def get_anthropic_api_key() -> str | None:
    return get_value(KEY_API) or settings.anthropic_api_key


def get_claude_model() -> str:
    return get_value(KEY_MODEL) or settings.claude_model
