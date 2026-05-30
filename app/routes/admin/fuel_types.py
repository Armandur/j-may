from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.deps import get_session, require_admin, verify_csrf
from app.models import FuelSubType, FuelType, User
from app.models.enums import FuelUnit
from app.templates_setup import flash, render

router = APIRouter(prefix="/admin/fuel-types")


@router.get("")
async def list_fuel_types(
    request: Request,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    types = session.exec(select(FuelType).order_by(FuelType.sort_order, FuelType.name)).all()
    subs_by_type: dict[int, list[FuelSubType]] = {}
    for ft in types:
        subs_by_type[ft.id] = list(
            session.exec(
                select(FuelSubType)
                .where(FuelSubType.fuel_type_id == ft.id)
                .order_by(FuelSubType.sort_order, FuelSubType.name)
            ).all()
        )
    return render(
        request,
        "admin/fuel_types.html",
        {"types": types, "subs_by_type": subs_by_type, "fuel_units": list(FuelUnit)},
        user=admin,
    )


@router.post("")
async def create_type(
    request: Request,
    name: str = Form(...),
    unit: FuelUnit = Form(FuelUnit.LITRE),
    sort_order: int = Form(0),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    name = name.strip()
    if session.exec(select(FuelType).where(FuelType.name == name)).first():
        flash(request, "Kategorin finns redan", "danger")
    else:
        session.add(FuelType(name=name, unit=unit, sort_order=sort_order))
        session.commit()
        flash(request, f"Kategorin {name} tillagd", "success")
    return RedirectResponse("/admin/fuel-types", status_code=302)


@router.post("/{type_id}/edit")
async def edit_type(
    request: Request,
    type_id: int,
    name: str = Form(...),
    unit: FuelUnit = Form(FuelUnit.LITRE),
    sort_order: int = Form(0),
    is_active: bool = Form(False),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    ft = session.get(FuelType, type_id)
    if not ft:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kategorin finns inte")
    ft.name = name.strip()
    ft.unit = unit
    ft.sort_order = sort_order
    ft.is_active = is_active
    session.add(ft)
    session.commit()
    flash(request, "Kategorin uppdaterad", "success")
    return RedirectResponse("/admin/fuel-types", status_code=302)


@router.post("/{type_id}/subtypes")
async def create_subtype(
    request: Request,
    type_id: int,
    name: str = Form(...),
    sort_order: int = Form(0),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    if not session.get(FuelType, type_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kategorin finns inte")
    session.add(FuelSubType(fuel_type_id=type_id, name=name.strip(), sort_order=sort_order))
    session.commit()
    flash(request, "Graden tillagd", "success")
    return RedirectResponse("/admin/fuel-types", status_code=302)


@router.post("/subtypes/{sub_id}/edit")
async def edit_subtype(
    request: Request,
    sub_id: int,
    name: str = Form(...),
    sort_order: int = Form(0),
    is_active: bool = Form(False),
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    sub = session.get(FuelSubType, sub_id)
    if not sub:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Graden finns inte")
    sub.name = name.strip()
    sub.sort_order = sort_order
    sub.is_active = is_active
    session.add(sub)
    session.commit()
    flash(request, "Graden uppdaterad", "success")
    return RedirectResponse("/admin/fuel-types", status_code=302)
