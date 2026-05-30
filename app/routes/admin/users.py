from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.auth import create_user, get_user_by_username, hash_password
from app.deps import get_session, require_admin, verify_csrf
from app.models import User
from app.models.enums import Role
from app.templates_setup import flash, render

router = APIRouter(prefix="/admin")


@router.get("")
async def admin_home(
    request: Request,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    users = session.exec(select(User).order_by(User.username)).all()
    return render(request, "admin/users.html", {"users": users}, user=admin)


@router.post("/users")
async def create(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    role: Role = Form(Role.USER),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    if get_user_by_username(session, username.strip()):
        flash(request, "Användarnamnet är upptaget", "danger")
    else:
        create_user(
            session,
            username=username.strip(),
            password=password,
            role=role,
            must_change_password=True,
        )
        flash(request, f"Användare {username} skapad (måste byta lösenord)", "success")
    return RedirectResponse("/admin", status_code=302)


@router.post("/users/{user_id}/role")
async def set_role(
    request: Request,
    user_id: int,
    role: Role = Form(...),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Användaren finns inte")
    if target.id == admin.id and role != Role.ADMIN:
        flash(request, "Du kan inte ta bort din egen admin-roll", "danger")
        return RedirectResponse("/admin", status_code=302)
    target.role = role
    session.add(target)
    session.commit()
    flash(request, f"{target.username} är nu {role}", "success")
    return RedirectResponse("/admin", status_code=302)


@router.post("/users/{user_id}/reset-password")
async def reset_password(
    request: Request,
    user_id: int,
    password: str = Form(...),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Användaren finns inte")
    target.password_hash = hash_password(password)
    target.must_change_password = True
    session.add(target)
    session.commit()
    flash(request, f"Lösenord återställt för {target.username}", "success")
    return RedirectResponse("/admin", status_code=302)
