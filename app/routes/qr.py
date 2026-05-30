"""QR-inloggning till en specifik bil.

QR-koden är knuten till BILEN, inte en användare - två förare kan dela bil.
En token ger en scope-begränsad session som BARA kan logga tankning för sin
bil. Har bilen flera förare får man välja vem som tankar/kör just nu;
tankningen attribueras till den valda föraren. Tokens är revokerbara.
Hanteringen (skapa/skriv ut/revokera) kräver full inloggning och åtkomst."""

import io

import qrcode
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from sqlmodel import Session, select

from app.deps import get_session, require_auth, verify_csrf
from app.models import Fillup, User, Vehicle, VehicleAccessToken
from app.routes.fillups import _parse_date, _resolve_amounts
from app.services import fuel as fuelsvc
from app.services import stations as ssvc
from app.services import validation as valsvc
from app.services import vehicles as vsvc
from app.templates_setup import flash, render

router = APIRouter()


# --- Scope-begränsad QR-session ---------------------------------------------

def require_qr(
    request: Request, session: Session = Depends(get_session)
) -> tuple[VehicleAccessToken, Vehicle]:
    tok = request.session.get("qr_token")
    if not tok:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "QR-session krävs", headers={"Location": "/login"}
        )
    row = session.exec(
        select(VehicleAccessToken)
        .where(VehicleAccessToken.token == tok)
        .where(VehicleAccessToken.is_active)
    ).first()
    if not row:
        request.session.pop("qr_token", None)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "QR-koden är inte längre giltig",
            headers={"Location": "/login"},
        )
    vehicle = session.get(Vehicle, row.vehicle_id)
    if not vehicle:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return row, vehicle


@router.get("/qr/{token}")
async def qr_enter(token: str, request: Request, session: Session = Depends(get_session)):
    row = session.exec(
        select(VehicleAccessToken)
        .where(VehicleAccessToken.token == token)
        .where(VehicleAccessToken.is_active)
    ).first()
    if not row:
        flash(request, "QR-koden är ogiltig eller återkallad", "danger")
        return RedirectResponse("/login", status_code=302)
    # Scope-begränsad session: bara qr_token, aldrig user_id.
    request.session["qr_token"] = token
    request.session.pop("qr_driver_id", None)  # välj förare på nytt
    return RedirectResponse("/qr", status_code=302)


@router.get("/qr")
async def qr_home(
    request: Request,
    ctx: tuple[VehicleAccessToken, Vehicle] = Depends(require_qr),
    session: Session = Depends(get_session),
):
    _row, vehicle = ctx
    members = vsvc.members_of(session, vehicle.id)
    member_ids = [u.id for u, _ in members]

    driver_id = request.session.get("qr_driver_id")
    if driver_id not in member_ids:
        driver_id = None
        request.session.pop("qr_driver_id", None)
    # En enda förare -> välj automatiskt.
    if driver_id is None and len(members) == 1:
        driver_id = members[0][0].id
        request.session["qr_driver_id"] = driver_id

    # Flera förare och ingen vald -> visa förarval.
    if driver_id is None:
        return render(
            request, "qr/driver.html", {"vehicle": vehicle, "members": members}, user=None
        )

    driver = session.get(User, driver_id)
    return render(
        request,
        "qr/fillup.html",
        _fillup_ctx(session, vehicle, driver, len(members) > 1, _now_local()),
        user=None,
    )


def _fillup_ctx(
    session, vehicle, driver, multi_driver, today, *, pending=None, warnings=None
) -> dict:
    return {
        "vehicle": vehicle,
        "driver": driver,
        "multi_driver": multi_driver,
        "fuel_groups": fuelsvc.active_grouped(session),
        "stations": ssvc.all_stations(session),
        "chain_names": ssvc.chain_names(session),
        "today": today,
        "pending": pending,
        "warnings": warnings,
    }


@router.post("/qr/driver")
async def qr_set_driver(
    request: Request,
    driver_id: int = Form(...),
    ctx: tuple[VehicleAccessToken, Vehicle] = Depends(require_qr),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _row, vehicle = ctx
    member_ids = [u.id for u, _ in vsvc.members_of(session, vehicle.id)]
    if driver_id not in member_ids:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ogiltig förare för bilen")
    request.session["qr_driver_id"] = driver_id
    return RedirectResponse("/qr", status_code=302)


def _now_local() -> str:
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%dT%H:%M")


@router.post("/qr/fillup")
async def qr_create_fillup(
    request: Request,
    date: str = Form(""),
    fuel_sub_type_id: str = Form(""),
    filling_station_id: str = Form(""),
    fuel_quantity: float = Form(...),
    per_unit_price: str = Form(""),
    total_amount: str = Form(""),
    odo_reading: int = Form(...),
    is_tank_full: bool = Form(False),
    comments: str = Form(""),
    confirmed: bool = Form(False),
    ctx: tuple[VehicleAccessToken, Vehicle] = Depends(require_qr),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _row, vehicle = ctx
    members = vsvc.members_of(session, vehicle.id)
    member_ids = [u.id for u, _ in members]
    driver_id = request.session.get("qr_driver_id")
    if driver_id not in member_ids:
        # Föraren har inte valts (eller är inte längre medlem) - tillbaka till val.
        return RedirectResponse("/qr", status_code=302)
    total, per_unit = _resolve_amounts(fuel_quantity, per_unit_price, total_amount)
    fillup = Fillup(
        vehicle_id=vehicle.id,
        user_id=driver_id,  # attribueras till vald förare
        date=_parse_date(date),
        fuel_sub_type_id=int(fuel_sub_type_id) if fuel_sub_type_id else None,
        filling_station_id=int(filling_station_id) if filling_station_id else None,
        fuel_unit=vehicle.fuel_unit,
        fuel_quantity=fuel_quantity,
        per_unit_price=per_unit,
        total_amount=total,
        odo_reading=odo_reading,
        is_tank_full=is_tank_full,
        comments=comments.strip() or None,
        currency="SEK",
        distance_unit=vehicle.distance_unit,
    )

    warnings = valsvc.fillup_warnings(
        session, vehicle, odo_reading=odo_reading, fuel_quantity=fuel_quantity,
        per_unit_price=per_unit,
    )
    if warnings and not confirmed:
        driver = session.get(User, driver_id)
        return render(
            request,
            "qr/fillup.html",
            _fillup_ctx(
                session, vehicle, driver, len(members) > 1,
                date or _now_local(), pending=fillup, warnings=warnings,
            ),
            user=None,
        )

    session.add(fillup)
    session.commit()
    flash(request, "Tankning registrerad", "success")
    return RedirectResponse("/qr", status_code=302)


@router.post("/qr/logout")
async def qr_logout(request: Request, _: None = Depends(verify_csrf)):
    request.session.pop("qr_token", None)
    request.session.pop("qr_driver_id", None)
    return RedirectResponse("/login", status_code=302)


# --- Tokenhantering (kräver full inloggning + åtkomst till bilen) -----------

def _require_access(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if not vehicle or not vsvc.user_can_access(session, user, vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return vehicle


@router.post("/vehicles/{vehicle_id}/qr-tokens")
async def create_token(
    request: Request,
    vehicle_id: int,
    label: str = Form(""),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    _require_access(session, user, vehicle_id)
    session.add(
        VehicleAccessToken(
            vehicle_id=vehicle_id,
            created_by=user.id,
            label=label.strip() or None,
        )
    )
    session.commit()
    flash(request, "QR-kod skapad", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}", status_code=302)


@router.post("/qr-tokens/{token_id}/revoke")
async def revoke_token(
    request: Request,
    token_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    row = session.get(VehicleAccessToken, token_id)
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "QR-koden finns inte")
    if row.created_by != user.id and not vsvc.user_is_owner(session, user, row.vehicle_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Du får inte återkalla denna")
    row.is_active = False
    session.add(row)
    session.commit()
    flash(request, "QR-kod återkallad", "success")
    return RedirectResponse(f"/vehicles/{row.vehicle_id}", status_code=302)


@router.get("/qr-tokens/{token_id}.png")
async def token_qr_png(
    token_id: int,
    request: Request,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    row = session.get(VehicleAccessToken, token_id)
    if not row or not vsvc.user_can_access(session, user, row.vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "QR-koden finns inte")
    target = str(request.base_url).rstrip("/") + f"/qr/{row.token}"
    img = qrcode.make(target)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), media_type="image/png")
