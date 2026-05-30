"""Bensinmackar: avståndsberäkning och närhetssökning.

Abstraherad så OSM-matchning (Overpass amenity=fuel) kan läggas till senare
utan att röra UI - då fylls FillingStation.osm_id/brand i."""

import math

from sqlmodel import Session, select

from app.models import FillingStation


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Avstånd i meter mellan två lat/lon-punkter."""
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def all_stations(session: Session) -> list[FillingStation]:
    return list(session.exec(select(FillingStation).order_by(FillingStation.name)).all())


def nearby(
    session: Session, lat: float, lon: float, limit: int = 12
) -> list[tuple[FillingStation, float]]:
    """Mackar sorterade på avstånd (meter) från given position."""
    stations = session.exec(select(FillingStation)).all()
    ranked = [
        (s, haversine_m(lat, lon, s.latitude, s.longitude)) for s in stations
    ]
    ranked.sort(key=lambda t: t[1])
    return ranked[:limit]


def create_station(
    session: Session,
    *,
    name: str,
    latitude: float,
    longitude: float,
    brand: str | None = None,
    created_by: int | None = None,
) -> FillingStation:
    station = FillingStation(
        name=name.strip(),
        latitude=latitude,
        longitude=longitude,
        brand=(brand or "").strip() or None,
        created_by=created_by,
    )
    session.add(station)
    session.commit()
    session.refresh(station)
    return station
