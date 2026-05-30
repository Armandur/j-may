from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.auth import get_user_by_username, hash_password, verify_password
from app.deps import current_user, get_session, require_auth, verify_csrf
from app.models import User
from app.templates_setup import flash, render

router = APIRouter()


@router.get("/login")
async def login_form(request: Request, user: User | None = Depends(current_user)):
    if user:
        return RedirectResponse("/", status_code=302)
    return render(request, "auth/login.html")


@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    user = get_user_by_username(session, username)
    if not user or not verify_password(password, user.password_hash):
        flash(request, "Fel användarnamn eller lösenord", "danger")
        return RedirectResponse("/login", status_code=302)

    user.last_login_at = datetime.utcnow()
    session.add(user)
    session.commit()
    request.session["user_id"] = user.id
    request.session["pw_change_required"] = user.must_change_password

    if user.must_change_password:
        return RedirectResponse("/change-password", status_code=302)
    return RedirectResponse("/", status_code=302)


@router.post("/logout")
async def logout(request: Request, _: None = Depends(verify_csrf)):
    request.session.pop("user_id", None)
    return RedirectResponse("/", status_code=302)


@router.get("/change-password")
async def change_password_form(request: Request, user: User = Depends(require_auth)):
    return render(request, "auth/change_password.html", user=user)


@router.post("/change-password")
async def change_password(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    new_password2: str = Form(...),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    if not verify_password(current_password, user.password_hash):
        flash(request, "Nuvarande lösenord stämmer inte", "danger")
        return RedirectResponse("/change-password", status_code=302)
    if len(new_password) < 8:
        flash(request, "Nytt lösenord måste vara minst 8 tecken", "danger")
        return RedirectResponse("/change-password", status_code=302)
    if new_password != new_password2:
        flash(request, "Lösenorden matchar inte", "danger")
        return RedirectResponse("/change-password", status_code=302)

    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    session.add(user)
    session.commit()
    request.session.pop("pw_change_required", None)
    flash(request, "Lösenordet uppdaterat", "success")
    return RedirectResponse("/", status_code=302)
