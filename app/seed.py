"""Skapar initial admin-användare vid uppstart om INITIAL_ADMIN_* är satt."""

from loguru import logger
from sqlmodel import Session, select

from app.auth import create_user
from app.config import settings
from app.db import engine
from app.models import User
from app.models.enums import Role


def seed_initial_admin() -> None:
    if not settings.initial_admin_username or not settings.initial_admin_password:
        return
    with Session(engine) as session:
        existing = session.exec(
            select(User).where(User.username == settings.initial_admin_username)
        ).first()
        if existing:
            return
        create_user(
            session,
            username=settings.initial_admin_username,
            password=settings.initial_admin_password,
            role=Role.ADMIN,
            must_change_password=True,
        )
        logger.info("Skapade initial admin: {}", settings.initial_admin_username)
