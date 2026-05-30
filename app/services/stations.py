"""Bensinmackar: avståndsberäkning och närhetssökning.

Abstraherad så OSM-matchning (Overpass amenity=fuel) kan läggas till senare
utan att röra UI - då fylls FillingStation.osm_id/brand i."""

import math

from sqlmodel import Session, select

from app.models import FillingStation, StationChain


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
    chain_id: int | None = None,
    created_by: int | None = None,
) -> FillingStation:
    station = FillingStation(
        name=name.strip(),
        latitude=latitude,
        longitude=longitude,
        chain_id=chain_id,
        created_by=created_by,
    )
    session.add(station)
    session.commit()
    session.refresh(station)
    return station


def all_chains(session: Session) -> list[StationChain]:
    return list(session.exec(select(StationChain).order_by(StationChain.name)).all())


def chain_names(session: Session) -> dict[int, str]:
    return {ch.id: ch.name for ch in session.exec(select(StationChain)).all()}


def station_chain_label(session: Session, station: FillingStation) -> str | None:
    """Kedjenamn för en station, med fritext-brand som fallback."""
    if station.chain_id:
        ch = session.get(StationChain, station.chain_id)
        if ch:
            return ch.name
    return station.brand


def create_chain(session: Session, name: str) -> StationChain | None:
    name = name.strip()
    if not name or session.exec(select(StationChain).where(StationChain.name == name)).first():
        return None
    chain = StationChain(name=name)
    session.add(chain)
    session.commit()
    session.refresh(chain)
    return chain
