from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlmodel import Session, select

from app.deps import get_session, require_auth, verify_csrf
from app.models import Fillup, FillingStation, StationChain, User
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
    counts = {
        s.id: len(session.exec(select(Fillup).where(Fillup.filling_station_id == s.id)).all())
        for s in stations
    }
    # Centrera add-formulärets karta på senast tillagda station så vyn inte
    # hoppar tillbaka till Sverige-översikt efter att man sparat en plats.
    recent = session.exec(
        select(FillingStation).order_by(FillingStation.created_at.desc())
    ).first()
    map_center = [recent.latitude, recent.longitude] if recent else None
    return render(
        request,
        "stations/list.html",
        {
            "stations": stations,
            "counts": counts,
            "chains": ssvc.all_chains(session),
            "chain_names": ssvc.chain_names(session),
            "map_center": map_center,
        },
        user=user,
    )


@router.get("/stations/nearby")
async def stations_nearby(
    lat: float = Query(...),
    lon: float = Query(...),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    """JSON med närmaste stationer - används av tankningsformuläret."""
    ranked = ssvc.nearby(session, lat, lon)
    return JSONResponse(
        [
            {
                "id": s.id,
                "name": s.name,
                "chain": ssvc.station_chain_label(session, s),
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
    chain_id: str = Form(""),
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
        chain_id=int(chain_id) if chain_id else None,
        created_by=user.id,
    )
    if ajax:
        return JSONResponse(
            {
                "id": station.id,
                "name": station.name,
                "chain": ssvc.station_chain_label(session, station),
            }
        )
    flash(request, f"Stationen {station.name} tillagd", "success")
    return RedirectResponse("/stations", status_code=302)


@router.post("/stations/chains")
async def create_chain(
    request: Request,
    name: str = Form(...),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    chain = ssvc.create_chain(session, name)
    if chain:
        flash(request, f"Kedjan {chain.name} tillagd", "success")
    else:
        flash(request, "Kedjan finns redan eller saknar namn", "danger")
    return RedirectResponse("/stations", status_code=302)


@router.post("/stations/chains/{chain_id}/delete")
async def delete_chain(
    request: Request,
    chain_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    chain = session.get(StationChain, chain_id)
    if not chain:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Kedjan finns inte")
    for s in session.exec(
        select(FillingStation).where(FillingStation.chain_id == chain_id)
    ).all():
        s.chain_id = None
        session.add(s)
    session.delete(chain)
    session.commit()
    flash(request, "Kedjan borttagen", "success")
    return RedirectResponse("/stations", status_code=302)


@router.get("/stations/{station_id}/edit")
async def edit_station_form(
    request: Request,
    station_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    station = session.get(FillingStation, station_id)
    if not station:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Stationen finns inte")
    return render(
        request,
        "stations/edit.html",
        {"station": station, "chains": ssvc.all_chains(session)},
        user=user,
    )


@router.post("/stations/{station_id}/edit")
async def edit_station(
    request: Request,
    station_id: int,
    name: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    chain_id: str = Form(""),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    station = session.get(FillingStation, station_id)
    if not station:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Stationen finns inte")
    station.name = name.strip()
    station.latitude = latitude
    station.longitude = longitude
    station.chain_id = int(chain_id) if chain_id else None
    session.add(station)
    session.commit()
    flash(request, "Stationen uppdaterad", "success")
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
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Stationen finns inte")
    # Lossa kopplingen från tankningar men behåll historiken.
    for f in session.exec(
        select(Fillup).where(Fillup.filling_station_id == station_id)
    ).all():
        f.filling_station_id = None
        session.add(f)
    session.delete(station)
    session.commit()
    flash(request, "Stationen borttagen", "success")
    return RedirectResponse("/stations", status_code=302)
