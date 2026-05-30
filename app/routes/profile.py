from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.deps import get_session, require_auth, verify_csrf
from app.models import User
from app.models.enums import ConsumptionUnit, DistanceUnit
from app.templates_setup import flash, render

router = APIRouter()


@router.get("/profile")
async def profile(request: Request, user: User = Depends(require_auth)):
    return render(
        request,
        "profile.html",
        {
            "consumption_units": list(ConsumptionUnit),
            "distance_units": list(DistanceUnit),
        },
        user=user,
    )


@router.post("/profile")
async def update_profile(
    request: Request,
    consumption_unit: ConsumptionUnit = Form(...),
    distance_unit: DistanceUnit = Form(...),
    currency: str = Form("SEK"),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    user.consumption_unit = consumption_unit
    user.distance_unit = distance_unit
    user.currency = currency.strip() or "SEK"
    session.add(user)
    session.commit()
    flash(request, "Inställningar sparade", "success")
    return RedirectResponse("/profile", status_code=302)
