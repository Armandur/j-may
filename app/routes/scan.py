"""Endpoints för kameraskanning: pump, kvitto, odometer.

Tar emot en bild (multipart), kör Claude Vision och returnerar extraherade
värden som JSON. Sparar aldrig något - tankningsformuläret bekräftar."""

from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from fastapi.responses import JSONResponse
from sqlmodel import Session

from app.deps import get_session, require_auth, verify_csrf
from app.models import User
from app.services import fuel as fuelsvc
from app.services import vehicles as vsvc
from app.services import vision
from app.templates_setup import render

router = APIRouter()


@router.get("/scan")
async def scan_home(
    request: Request,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicles = vsvc.vehicles_for_user(session, user)
    return render(request, "scan/index.html", {"vehicles": vehicles}, user=user)


async def _read_image(image: UploadFile | None) -> bytes | None:
    if not image or not image.filename:
        return None
    raw = await image.read()
    return raw or None


def _err(msg: str, code: int = status.HTTP_400_BAD_REQUEST) -> JSONResponse:
    return JSONResponse({"error": msg}, status_code=code)


@router.post("/scan/pump")
async def scan_pump(
    request: Request,
    image: UploadFile | None = File(None),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    raw = await _read_image(image)
    if not raw:
        return _err("Ingen bild togs emot")
    grade_map = fuelsvc.grade_label_map(session)
    try:
        data = await vision.scan_pump(raw, list(grade_map.keys()))
    except vision.VisionError as e:
        return _err(str(e))
    grade = data.get("fuel_grade")
    return JSONResponse(
        {
            "fuel_quantity": data.get("fuel_quantity"),
            "per_unit_price": data.get("price_per_unit"),
            "total_amount": data.get("total_amount"),
            "fuel_sub_type_id": grade_map.get(grade) if grade else None,
        }
    )


@router.post("/scan/receipt")
async def scan_receipt(
    request: Request,
    image: UploadFile | None = File(None),
    user: User = Depends(require_auth),
    _: None = Depends(verify_csrf),
):
    raw = await _read_image(image)
    if not raw:
        return _err("Ingen bild togs emot")
    try:
        data = await vision.scan_receipt(raw)
    except vision.VisionError as e:
        return _err(str(e))
    return JSONResponse(
        {
            "total_amount": data.get("total_amount"),
            "fuel_quantity": data.get("fuel_quantity"),
            "per_unit_price": data.get("price_per_unit"),
        }
    )


@router.post("/scan/odometer")
async def scan_odometer(
    request: Request,
    image: UploadFile | None = File(None),
    user: User = Depends(require_auth),
    _: None = Depends(verify_csrf),
):
    raw = await _read_image(image)
    if not raw:
        return _err("Ingen bild togs emot")
    try:
        data = await vision.scan_odometer(raw)
    except vision.VisionError as e:
        return _err(str(e))
    return JSONResponse({"odo_reading": data.get("odo_reading")})
