from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.auth import get_user_by_username
from app.deps import get_session, require_auth, verify_csrf
from app.models import Expense, Fillup, User, Vehicle, VehicleAccessToken
from app.models.enums import DISTANCE_UNIT_LABEL, DistanceUnit, FuelUnit
from app.services import alerts as asvc
from app.services import charts as chartsvc
from app.services import fuel as fuelsvc
from app.services import vehicles as vsvc
from app.services.stats import vehicle_stats
from app.utils.images import delete_vehicle_image, save_vehicle_image
from app.templates_setup import flash, render

router = APIRouter(prefix="/vehicles")


def _require_access(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if not vehicle or not vsvc.user_can_access(session, user, vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return vehicle


def _require_owner(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = _require_access(session, user, vehicle_id)
    if not vsvc.user_is_owner(session, user, vehicle_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Bara ägare kan göra detta")
    return vehicle


@router.get("")
async def list_vehicles(
    request: Request,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicles = vsvc.vehicles_for_user(session, user)
    stats = {v.id: vehicle_stats(session, v.id) for v in vehicles}
    overdue = {
        v.id: asvc.overdue_count(session, v.id, stats[v.id].latest_odo) for v in vehicles
    }
    return render(
        request,
        "vehicles/list.html",
        {"vehicles": vehicles, "stats": stats, "overdue": overdue},
        user=user,
    )


@router.get("/new")
async def new_vehicle(
    request: Request,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    return render(
        request,
        "vehicles/form.html",
        {
            "vehicle": None,
            "fuel_groups": fuelsvc.active_grouped(session),
            "distance_units": list(DistanceUnit),
        },
        user=user,
    )


@router.post("")
async def create_vehicle(
    request: Request,
    nickname: str = Form(...),
    registration: str = Form(""),
    make: str = Form(""),
    model: str = Form(""),
    year_of_manufacture: str = Form(""),
    engine_size: str = Form(""),
    default_fuel_sub_type_id: str = Form(""),
    distance_unit: DistanceUnit = Form(DistanceUnit.KILOMETERS),
    color: str = Form(""),
    image: UploadFile | None = File(None),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    sub_id = int(default_fuel_sub_type_id) if default_fuel_sub_type_id else None
    vehicle = Vehicle(
        nickname=nickname.strip(),
        registration=registration.strip() or None,
        make=make.strip() or None,
        model=model.strip() or None,
        year_of_manufacture=int(year_of_manufacture) if year_of_manufacture.strip() else None,
        engine_size=float(engine_size) if engine_size.strip() else None,
        default_fuel_sub_type_id=sub_id,
        fuel_unit=fuelsvc.unit_for_subtype(session, sub_id) or FuelUnit.LITRE,
        distance_unit=distance_unit,
        color=color.strip() or None,
    )
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    await _maybe_save_image(session, vehicle, image)
    vsvc.add_member(session, vehicle.id, user.id, is_owner=True)
    flash(request, "Bilen tillagd", "success")
    return RedirectResponse(f"/vehicles/{vehicle.id}", status_code=302)


async def _maybe_save_image(
    session: Session, vehicle: Vehicle, image: UploadFile | None
) -> None:
    """Spara uppladdad bild om en sådan finns. Tom fil ignoreras."""
    if not image or not image.filename:
        return
    raw = await image.read()
    if not raw:
        return
    filename = save_vehicle_image(raw, vehicle.id)
    if filename:
        vehicle.image_filename = filename
        session.add(vehicle)
        session.commit()


@router.get("/{vehicle_id}")
async def vehicle_detail(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_access(session, user, vehicle_id)
    stats = vehicle_stats(session, vehicle_id)
    recent_fillups = session.exec(
        select(Fillup)
        .where(Fillup.vehicle_id == vehicle_id)
        .order_by(Fillup.date.desc())
        .limit(5)
    ).all()
    recent_expenses = session.exec(
        select(Expense)
        .where(Expense.vehicle_id == vehicle_id)
        .order_by(Expense.date.desc())
        .limit(5)
    ).all()
    from datetime import date

    dist_label = DISTANCE_UNIT_LABEL.get(vehicle.distance_unit, "km")
    alerts = asvc.active_alerts(session, vehicle_id)
    alert_status = {
        a.id: asvc.alert_status(a, stats.latest_odo, date.today(), dist_label) for a in alerts
    }
    members = vsvc.members_of(session, vehicle_id)
    qr_tokens = session.exec(
        select(VehicleAccessToken)
        .where(VehicleAccessToken.vehicle_id == vehicle_id)
        .where(VehicleAccessToken.is_active)
        .order_by(VehicleAccessToken.created_at.desc())
    ).all()
    return render(
        request,
        "vehicles/detail.html",
        {
            "vehicle": vehicle,
            "stats": stats,
            "recent_fillups": recent_fillups,
            "recent_expenses": recent_expenses,
            "members": members,
            "qr_tokens": qr_tokens,
            "alerts": alerts,
            "alert_status": alert_status,
            "is_owner": vsvc.user_is_owner(session, user, vehicle_id),
            "consumption_points": chartsvc.consumption_points(
                session, vehicle_id, user.consumption_unit
            ),
            "price_points": chartsvc.price_points(session, vehicle_id),
            "monthly": chartsvc.monthly_costs(session, vehicle_id),
        },
        user=user,
    )


@router.get("/{vehicle_id}/edit")
async def edit_vehicle(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_owner(session, user, vehicle_id)
    return render(
        request,
        "vehicles/form.html",
        {
            "vehicle": vehicle,
            "fuel_groups": fuelsvc.active_grouped(session),
            "distance_units": list(DistanceUnit),
        },
        user=user,
    )


@router.post("/{vehicle_id}/edit")
async def update_vehicle(
    request: Request,
    vehicle_id: int,
    nickname: str = Form(...),
    registration: str = Form(""),
    make: str = Form(""),
    model: str = Form(""),
    year_of_manufacture: str = Form(""),
    engine_size: str = Form(""),
    default_fuel_sub_type_id: str = Form(""),
    distance_unit: DistanceUnit = Form(DistanceUnit.KILOMETERS),
    color: str = Form(""),
    image: UploadFile | None = File(None),
    remove_image: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = _require_owner(session, user, vehicle_id)
    sub_id = int(default_fuel_sub_type_id) if default_fuel_sub_type_id else None
    vehicle.nickname = nickname.strip()
    vehicle.registration = registration.strip() or None
    vehicle.make = make.strip() or None
    vehicle.model = model.strip() or None
    vehicle.year_of_manufacture = (
        int(year_of_manufacture) if year_of_manufacture.strip() else None
    )
    vehicle.engine_size = float(engine_size) if engine_size.strip() else None
    vehicle.default_fuel_sub_type_id = sub_id
    vehicle.fuel_unit = fuelsvc.unit_for_subtype(session, sub_id) or vehicle.fuel_unit
    vehicle.distance_unit = distance_unit
    vehicle.color = color.strip() or None
    if remove_image and vehicle.image_filename:
        delete_vehicle_image(vehicle.image_filename)
        vehicle.image_filename = None
    session.add(vehicle)
    session.commit()
    await _maybe_save_image(session, vehicle, image)
    flash(request, "Bilen uppdaterad", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)


@router.post("/{vehicle_id}/delete")
async def delete_vehicle(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = _require_owner(session, user, vehicle_id)
    delete_vehicle_image(vehicle.image_filename)
    for f in session.exec(select(Fillup).where(Fillup.vehicle_id == vehicle_id)).all():
        session.delete(f)
    for e in session.exec(select(Expense).where(Expense.vehicle_id == vehicle_id)).all():
        session.delete(e)
    for u, _owner in vsvc.members_of(session, vehicle_id):
        vsvc.remove_member(session, vehicle_id, u.id)
    session.delete(session.get(Vehicle, vehicle_id))
    session.commit()
    flash(request, "Bilen borttagen", "success")
    return RedirectResponse("/vehicles", status_code=302)


@router.post("/{vehicle_id}/members")
async def add_member(
    request: Request,
    vehicle_id: int,
    username: str = Form(...),
    is_owner: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _require_owner(session, user, vehicle_id)
    target = get_user_by_username(session, username.strip())
    if not target:
        flash(request, f"Hittar ingen användare '{username}'", "danger")
    else:
        vsvc.add_member(session, vehicle_id, target.id, is_owner=is_owner)
        flash(request, f"{target.username} har nu åtkomst", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)


@router.post("/{vehicle_id}/members/{member_id}/remove")
async def remove_member(
    request: Request,
    vehicle_id: int,
    member_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _require_owner(session, user, vehicle_id)
    vsvc.remove_member(session, vehicle_id, member_id)
    flash(request, "Åtkomst borttagen", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)
