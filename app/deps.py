"""FastAPI-dependencies: session, current_user, CSRF, rollkrav."""

import secrets
from collections.abc import Iterator

from fastapi import Depends, Form, HTTPException, Request, status
from sqlmodel import Session, select

from app.db import engine
from app.models import User, VehicleAccessToken
from app.models.enums import Role


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def get_csrf_token(request: Request) -> str:
    if "csrf_token" not in request.session:
        request.session["csrf_token"] = secrets.token_urlsafe(32)
    return request.session["csrf_token"]


def verify_csrf(request: Request, csrf_token: str = Form(...)) -> None:
    expected = request.session.get("csrf_token")
    if not expected or not secrets.compare_digest(expected, csrf_token):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ogiltig CSRF-token")


def current_user(
    request: Request,
    session: Session = Depends(get_session),
) -> User | None:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return session.get(User, user_id)


def require_auth(user: User | None = Depends(current_user)) -> User:
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Inloggning krävs",
            headers={"Location": "/login"},
        )
    return user


def require_admin(user: User = Depends(require_auth)) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Endast admin har åtkomst")
    return user


def require_any_session(
    request: Request, session: Session = Depends(get_session)
) -> None:
    """Tillåt antingen full inloggning eller en scope-begränsad QR-session.
    Används av skanning som ska fungera även i bilens QR-läge. En återkallad
    QR-token nekas (annars kan en kvarhållen cookie fortsätta bränna API-anrop)."""
    if request.session.get("user_id"):
        return
    tok = request.session.get("qr_token")
    if tok:
        row = session.exec(
            select(VehicleAccessToken)
            .where(VehicleAccessToken.token == tok)
            .where(VehicleAccessToken.is_active)
        ).first()
        if row:
            return
    raise HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Inloggning krävs",
        headers={"Location": "/login"},
    )
