from datetime import date, datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.deps import get_session, require_auth, verify_csrf
from app.models import User, Vehicle, VehicleAlert
from app.services import alerts as asvc
from app.services import vehicles as vsvc
from app.services.stats import vehicle_stats
from app.templates_setup import flash, render

router = APIRouter()


def _require_access(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if not vehicle or not vsvc.user_can_access(session, user, vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return vehicle


def _parse_date(value: str) -> date | None:
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


@router.post("/vehicles/{vehicle_id}/alerts")
async def create_alert(
    request: Request,
    vehicle_id: int,
    title: str = Form(...),
    notes: str = Form(""),
    distance_interval: str = Form(""),
    month_interval: str = Form(""),
    due_date: str = Form(""),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _require_access(session, user, vehicle_id)
    dist = int(distance_interval) if distance_interval.strip() else None
    months = int(month_interval) if month_interval.strip() else None
    fixed = _parse_date(due_date)

    if not dist and not months and not fixed:
        flash(request, "Ange minst distansintervall, tidsintervall eller datum", "danger")
        return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)

    today = date.today()
    current_odo = vehicle_stats(session, vehicle_id).latest_odo
    alert = VehicleAlert(
        vehicle_id=vehicle_id,
        title=title.strip(),
        notes=notes.strip() or None,
        created_by=user.id,
    )
    if fixed and not dist and not months:
        # Engångsdatum (t.ex. besiktning)
        alert.is_recurring = False
        alert.next_due_date = fixed
    else:
        alert.is_recurring = True
        if dist:
            alert.distance_interval = dist
            alert.next_due_odo = (current_odo or 0) + dist
        if months:
            alert.month_interval = months
            alert.next_due_date = asvc.add_months(today, months)
        elif fixed:
            alert.next_due_date = fixed
    session.add(alert)
    session.commit()
    flash(request, "Påminnelse skapad", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)


@router.post("/alerts/{alert_id}/complete")
async def complete_alert(
    request: Request,
    alert_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    alert = session.get(VehicleAlert, alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Påminnelsen finns inte")
    _require_access(session, user, alert.vehicle_id)
    current_odo = vehicle_stats(session, alert.vehicle_id).latest_odo
    asvc.complete(alert, current_odo, date.today())
    session.add(alert)
    session.commit()
    flash(request, "Markerad som utförd", "success")
    return RedirectResponse(f"/vehicles/{alert.vehicle_id}", status_code=302)


@router.post("/alerts/{alert_id}/delete")
async def delete_alert(
    request: Request,
    alert_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    alert = session.get(VehicleAlert, alert_id)
    if not alert:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Påminnelsen finns inte")
    vehicle_id = alert.vehicle_id
    _require_access(session, user, vehicle_id)
    session.delete(alert)
    session.commit()
    flash(request, "Påminnelse borttagen", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)
