from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.auth import get_user_by_username
from app.deps import get_session, require_auth, verify_csrf
from app.models import Expense, Fillup, User, Vehicle
from app.models.enums import DistanceUnit, FuelUnit
from app.services import vehicles as vsvc
from app.services.stats import vehicle_stats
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
    return render(
        request, "vehicles/list.html", {"vehicles": vehicles, "stats": stats}, user=user
    )


@router.get("/new")
async def new_vehicle(request: Request, user: User = Depends(require_auth)):
    return render(
        request,
        "vehicles/form.html",
        {"vehicle": None, "fuel_units": list(FuelUnit), "distance_units": list(DistanceUnit)},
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
    fuel_unit: FuelUnit = Form(FuelUnit.LITRE),
    distance_unit: DistanceUnit = Form(DistanceUnit.KILOMETERS),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = Vehicle(
        nickname=nickname.strip(),
        registration=registration.strip() or None,
        make=make.strip() or None,
        model=model.strip() or None,
        year_of_manufacture=int(year_of_manufacture) if year_of_manufacture.strip() else None,
        engine_size=float(engine_size) if engine_size.strip() else None,
        fuel_unit=fuel_unit,
        distance_unit=distance_unit,
    )
    session.add(vehicle)
    session.commit()
    session.refresh(vehicle)
    vsvc.add_member(session, vehicle.id, user.id, is_owner=True)
    flash(request, "Bilen tillagd", "success")
    return RedirectResponse(f"/vehicles/{vehicle.id}", status_code=302)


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
    members = vsvc.members_of(session, vehicle_id)
    return render(
        request,
        "vehicles/detail.html",
        {
            "vehicle": vehicle,
            "stats": stats,
            "recent_fillups": recent_fillups,
            "recent_expenses": recent_expenses,
            "members": members,
            "is_owner": vsvc.user_is_owner(session, user, vehicle_id),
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
            "fuel_units": list(FuelUnit),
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
    fuel_unit: FuelUnit = Form(FuelUnit.LITRE),
    distance_unit: DistanceUnit = Form(DistanceUnit.KILOMETERS),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = _require_owner(session, user, vehicle_id)
    vehicle.nickname = nickname.strip()
    vehicle.registration = registration.strip() or None
    vehicle.make = make.strip() or None
    vehicle.model = model.strip() or None
    vehicle.year_of_manufacture = (
        int(year_of_manufacture) if year_of_manufacture.strip() else None
    )
    vehicle.engine_size = float(engine_size) if engine_size.strip() else None
    vehicle.fuel_unit = fuel_unit
    vehicle.distance_unit = distance_unit
    session.add(vehicle)
    session.commit()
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
    _require_owner(session, user, vehicle_id)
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
