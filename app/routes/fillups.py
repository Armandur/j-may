from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.deps import get_session, require_auth, verify_csrf
from app.models import Fillup, FillingStation, User, Vehicle
from app.services import fuel as fuelsvc
from app.services import stations as ssvc
from app.services import validation as valsvc
from app.services import vehicles as vsvc
from app.services.stats import fillup_consumptions
from app.templates_setup import flash, render

router = APIRouter()


def _require_access(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if not vehicle or not vsvc.user_can_access(session, user, vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return vehicle


def _form_ctx(session: Session) -> dict:
    """Delade val-listor som tankningsformuläret behöver."""
    return {
        "fuel_json": fuelsvc.active_grouped_json(session),
        "stations": ssvc.all_stations(session),
        "chains": ssvc.all_chains(session),
        "chain_names": ssvc.chain_names(session),
    }


def _parse_date(value: str) -> datetime:
    value = value.strip()
    if not value:
        return datetime.utcnow()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return datetime.utcnow()


@router.get("/vehicles/{vehicle_id}/fillups")
async def list_fillups(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_access(session, user, vehicle_id)
    fillups = session.exec(
        select(Fillup).where(Fillup.vehicle_id == vehicle_id).order_by(Fillup.odo_reading.desc())
    ).all()
    consumptions = fillup_consumptions(session, vehicle_id)
    labels = {
        f.id: fuelsvc.subtype_label(session, f.fuel_sub_type_id) for f in fillups
    }
    station_cache: dict[int, str] = {}
    station_labels: dict[int, str | None] = {}
    for f in fillups:
        if not f.filling_station_id:
            station_labels[f.id] = None
            continue
        if f.filling_station_id not in station_cache:
            st = session.get(FillingStation, f.filling_station_id)
            station_cache[f.filling_station_id] = st.name if st else None
        station_labels[f.id] = station_cache[f.filling_station_id]
    return render(
        request,
        "fillups/list.html",
        {
            "vehicle": vehicle,
            "fillups": fillups,
            "consumptions": consumptions,
            "labels": labels,
            "station_labels": station_labels,
        },
        user=user,
    )


@router.get("/vehicles/{vehicle_id}/fillups/new")
async def new_fillup(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_access(session, user, vehicle_id)
    return render(
        request,
        "fillups/form.html",
        {
            "vehicle": vehicle,
            "fillup": None,
            "form_action": f"/vehicles/{vehicle_id}/fillups",
            "today": datetime.now().strftime("%Y-%m-%dT%H:%M"),
            **_form_ctx(session),
        },
        user=user,
    )


@router.post("/vehicles/{vehicle_id}/fillups")
async def create_fillup(
    request: Request,
    vehicle_id: int,
    date: str = Form(""),
    fuel_sub_type_id: str = Form(""),
    filling_station_id: str = Form(""),
    fuel_quantity: float = Form(...),
    per_unit_price: str = Form(""),
    total_amount: str = Form(""),
    odo_reading: int = Form(...),
    is_tank_full: bool = Form(False),
    has_missed_fillup: bool = Form(False),
    comments: str = Form(""),
    confirmed: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = _require_access(session, user, vehicle_id)
    total, per_unit = _resolve_amounts(fuel_quantity, per_unit_price, total_amount)
    fillup = Fillup(
        vehicle_id=vehicle_id,
        user_id=user.id,
        date=_parse_date(date),
        fuel_sub_type_id=int(fuel_sub_type_id) if fuel_sub_type_id else None,
        filling_station_id=int(filling_station_id) if filling_station_id else None,
        fuel_unit=vehicle.fuel_unit,
        fuel_quantity=fuel_quantity,
        per_unit_price=per_unit,
        total_amount=total,
        odo_reading=odo_reading,
        is_tank_full=is_tank_full,
        has_missed_fillup=has_missed_fillup,
        comments=comments.strip() or None,
        currency=user.currency,
        distance_unit=vehicle.distance_unit,
    )

    warnings = valsvc.fillup_warnings(
        session, vehicle, odo_reading=odo_reading, fuel_quantity=fuel_quantity,
        per_unit_price=per_unit,
    )
    if warnings and not confirmed:
        return render(
            request,
            "fillups/form.html",
            {
                "vehicle": vehicle,
                "fillup": fillup,
                "form_action": f"/vehicles/{vehicle_id}/fillups",
                "today": date or datetime.now().strftime("%Y-%m-%dT%H:%M"),
                "warnings": warnings,
                **_form_ctx(session),
            },
            user=user,
        )

    session.add(fillup)
    session.commit()
    flash(request, "Tankning sparad", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}/fillups", status_code=302)


@router.get("/fillups/{fillup_id}/edit")
async def edit_fillup(
    request: Request,
    fillup_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    fillup = session.get(Fillup, fillup_id)
    if not fillup:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tankningen finns inte")
    vehicle = _require_access(session, user, fillup.vehicle_id)
    return render(
        request,
        "fillups/form.html",
        {
            "vehicle": vehicle,
            "fillup": fillup,
            "form_action": f"/fillups/{fillup_id}/edit",
            "today": fillup.date.strftime("%Y-%m-%dT%H:%M"),
            **_form_ctx(session),
        },
        user=user,
    )


@router.post("/fillups/{fillup_id}/edit")
async def update_fillup(
    request: Request,
    fillup_id: int,
    date: str = Form(""),
    fuel_sub_type_id: str = Form(""),
    filling_station_id: str = Form(""),
    fuel_quantity: float = Form(...),
    per_unit_price: str = Form(""),
    total_amount: str = Form(""),
    odo_reading: int = Form(...),
    is_tank_full: bool = Form(False),
    has_missed_fillup: bool = Form(False),
    comments: str = Form(""),
    confirmed: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    fillup = session.get(Fillup, fillup_id)
    if not fillup:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tankningen finns inte")
    vehicle = _require_access(session, user, fillup.vehicle_id)
    total, per_unit = _resolve_amounts(fuel_quantity, per_unit_price, total_amount)

    warnings = valsvc.fillup_warnings(
        session, vehicle, odo_reading=odo_reading, fuel_quantity=fuel_quantity,
        per_unit_price=per_unit, fillup_id=fillup_id,
    )
    if warnings and not confirmed:
        # Spegla inmatningen i ett transient objekt för omrendering (sparas ej).
        preview = Fillup(
            vehicle_id=fillup.vehicle_id,
            user_id=fillup.user_id,
            date=_parse_date(date),
            fuel_sub_type_id=int(fuel_sub_type_id) if fuel_sub_type_id else None,
            filling_station_id=int(filling_station_id) if filling_station_id else None,
            fuel_quantity=fuel_quantity,
            per_unit_price=per_unit,
            total_amount=total,
            odo_reading=odo_reading,
            is_tank_full=is_tank_full,
            has_missed_fillup=has_missed_fillup,
            comments=comments.strip() or None,
        )
        return render(
            request,
            "fillups/form.html",
            {
                "vehicle": vehicle,
                "fillup": preview,
                "form_action": f"/fillups/{fillup_id}/edit",
                "today": date or fillup.date.strftime("%Y-%m-%dT%H:%M"),
                "warnings": warnings,
                **_form_ctx(session),
            },
            user=user,
        )

    fillup.date = _parse_date(date)
    fillup.fuel_sub_type_id = int(fuel_sub_type_id) if fuel_sub_type_id else None
    fillup.filling_station_id = int(filling_station_id) if filling_station_id else None
    fillup.fuel_quantity = fuel_quantity
    fillup.per_unit_price = per_unit
    fillup.total_amount = total
    fillup.odo_reading = odo_reading
    fillup.is_tank_full = is_tank_full
    fillup.has_missed_fillup = has_missed_fillup
    fillup.comments = comments.strip() or None
    session.add(fillup)
    session.commit()
    flash(request, "Tankning uppdaterad", "success")
    return RedirectResponse(f"/vehicles/{fillup.vehicle_id}/fillups", status_code=302)


@router.post("/fillups/{fillup_id}/delete")
async def delete_fillup(
    request: Request,
    fillup_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    fillup = session.get(Fillup, fillup_id)
    if not fillup:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tankningen finns inte")
    vehicle_id = fillup.vehicle_id
    _require_access(session, user, vehicle_id)
    session.delete(fillup)
    session.commit()
    flash(request, "Tankning borttagen", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}/fillups", status_code=302)


def _resolve_amounts(
    quantity: float, per_unit_price: str, total_amount: str
) -> tuple[float, float]:
    """Räkna ut total och pris/enhet. Användaren anger oftast två av tre;
    den tredje härleds. Saknas båda pris och total blir de 0."""
    per_unit = float(per_unit_price) if per_unit_price.strip() else 0.0
    total = float(total_amount) if total_amount.strip() else 0.0
    if total and not per_unit and quantity:
        per_unit = total / quantity
    elif per_unit and not total and quantity:
        total = per_unit * quantity
    return total, per_unit
