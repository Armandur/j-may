from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from app.config import settings as env_settings
from app.deps import require_admin, verify_csrf
from app.models import User
from app.services import app_settings
from app.templates_setup import flash, render

router = APIRouter(prefix="/admin/settings")


def _mask(key: str | None) -> str:
    if not key:
        return ""
    return "••••" + key[-4:] if len(key) > 4 else "••••"


@router.get("")
async def settings_page(request: Request, admin: User = Depends(require_admin)):
    db_key = app_settings.get_value(app_settings.KEY_API)
    effective_key = app_settings.get_anthropic_api_key()
    return render(
        request,
        "admin/settings.html",
        {
            "model": app_settings.get_claude_model(),
            "db_model": app_settings.get_value(app_settings.KEY_MODEL),
            "env_model": env_settings.claude_model,
            "key_set": bool(effective_key),
            "key_source": "databas" if db_key else ("env" if env_settings.anthropic_api_key else None),
            "key_masked": _mask(effective_key),
        },
        user=admin,
    )


@router.post("")
async def update_settings(
    request: Request,
    claude_model: str = Form(""),
    api_key: str = Form(""),
    clear_key: bool = Form(False),
    admin: User = Depends(require_admin),
    _: None = Depends(verify_csrf),
):
    app_settings.set_value(app_settings.KEY_MODEL, claude_model.strip() or None)
    if clear_key:
        app_settings.set_value(app_settings.KEY_API, None)
        flash(request, "API-nyckel rensad (env-värdet används om det finns)", "success")
    elif api_key.strip():
        app_settings.set_value(app_settings.KEY_API, api_key.strip())
        flash(request, "Inställningar sparade (ny API-nyckel satt)", "success")
    else:
        flash(request, "Inställningar sparade", "success")
    return RedirectResponse("/admin/settings", status_code=302)
