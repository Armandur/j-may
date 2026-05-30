from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlmodel import Session, select

from app.deps import get_session, require_auth, verify_csrf
from app.models import Fillup, FillingStation, User
from app.services import stations as ssvc
from app.templates_setup import flash, render

router = APIRouter()


@router.get("/stations")
async def list_stations(
    request: Request,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    stations = ssvc.all_stations(session)
    usage = {
        s.id: session.exec(
            select(Fillup).where(Fillup.filling_station_id == s.id)
        ).all()
        for s in stations
    }
    counts = {sid: len(rows) for sid, rows in usage.items()}
    return render(
        request, "stations/list.html", {"stations": stations, "counts": counts}, user=user
    )


@router.get("/stations/nearby")
async def stations_nearby(
    lat: float = Query(...),
    lon: float = Query(...),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    """JSON med närmaste mackar - används av tankningsformuläret."""
    ranked = ssvc.nearby(session, lat, lon)
    return JSONResponse(
        [
            {
                "id": s.id,
                "name": s.name,
                "brand": s.brand,
                "distance_m": round(dist),
            }
            for s, dist in ranked
        ]
    )


@router.post("/stations")
async def create_station(
    request: Request,
    name: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    brand: str = Form(""),
    ajax: str = Form(""),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    station = ssvc.create_station(
        session,
        name=name,
        latitude=latitude,
        longitude=longitude,
        brand=brand,
        created_by=user.id,
    )
    if ajax:
        return JSONResponse(
            {"id": station.id, "name": station.name, "brand": station.brand}
        )
    flash(request, f"Macken {station.name} tillagd", "success")
    return RedirectResponse("/stations", status_code=302)


@router.post("/stations/{station_id}/delete")
async def delete_station(
    request: Request,
    station_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    station = session.get(FillingStation, station_id)
    if not station:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Macken finns inte")
    # Lossa kopplingen från tankningar men behåll historiken.
    for f in session.exec(
        select(Fillup).where(Fillup.filling_station_id == station_id)
    ).all():
        f.filling_station_id = None
        session.add(f)
    session.delete(station)
    session.commit()
    flash(request, "Macken borttagen", "success")
    return RedirectResponse("/stations", status_code=302)
