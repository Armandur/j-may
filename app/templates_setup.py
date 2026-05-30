"""Jinja2-uppsättning med render-helper och flash-meddelanden."""

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.models import User
from app.models.enums import (
    DISTANCE_UNIT_LABEL,
    FUEL_UNIT_LABEL,
    DistanceUnit,
    FuelUnit,
)

templates = Jinja2Templates(directory="app/templates")


def fuel_unit_label(unit) -> str:
    return FUEL_UNIT_LABEL.get(FuelUnit(unit), str(unit))


def distance_unit_label(unit) -> str:
    return DISTANCE_UNIT_LABEL.get(DistanceUnit(unit), str(unit))


templates.env.globals["fuel_unit_label"] = fuel_unit_label
templates.env.globals["distance_unit_label"] = distance_unit_label

from app.services.units import consumption_label, fmt_consumption  # noqa: E402

templates.env.globals["fmt_consumption"] = fmt_consumption
templates.env.globals["consumption_label"] = consumption_label


def render(
    request: Request,
    name: str,
    context: dict | None = None,
    *,
    user: User | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    """Rendera en template med default-kontext (request, csrf_token, user, flash)."""
    ctx: dict = {
        "request": request,
        "csrf_token": request.session.get("csrf_token", ""),
        "user": user,
        "flash": _pop_flash(request),
    }
    if context:
        ctx.update(context)
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)


def flash(request: Request, message: str, kind: str = "info") -> None:
    """Lagra ett meddelande i sessionen, visas vid nästa render."""
    request.session["_flash"] = {"message": message, "kind": kind}


def _pop_flash(request: Request) -> dict | None:
    return request.session.pop("_flash", None)
