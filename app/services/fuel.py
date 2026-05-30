"""Hjälpare för bränsletyper/grader till formulär och Vision-schema."""

from sqlmodel import Session, select

from app.models import FuelSubType, FuelType


def active_grouped(session: Session) -> list[tuple[FuelType, list[FuelSubType]]]:
    """Aktiva kategorier med sina aktiva grader, sorterade. Tomma kategorier
    utelämnas."""
    types = session.exec(
        select(FuelType).where(FuelType.is_active).order_by(FuelType.sort_order, FuelType.name)
    ).all()
    out: list[tuple[FuelType, list[FuelSubType]]] = []
    for ft in types:
        subs = session.exec(
            select(FuelSubType)
            .where(FuelSubType.fuel_type_id == ft.id)
            .where(FuelSubType.is_active)
            .order_by(FuelSubType.sort_order, FuelSubType.name)
        ).all()
        if subs:
            out.append((ft, list(subs)))
    return out


def active_grouped_json(session: Session) -> list[dict]:
    """Som active_grouped men som vanliga dicts för inbäddning i JS/JSON."""
    return [
        {
            "id": ft.id,
            "name": ft.name,
            "subs": [{"id": s.id, "name": s.name} for s in subs],
        }
        for ft, subs in active_grouped(session)
    ]


def grade_label_map(session: Session) -> dict[str, int]:
    """{'Bensin 95 oktan': sub_id, ...} för aktiva grader - används för att
    mappa Visions valda grad tillbaka till en fuel_sub_type_id."""
    out: dict[str, int] = {}
    for ft, subs in active_grouped(session):
        for s in subs:
            out[f"{ft.name} {s.name}"] = s.id
    return out


def unit_for_subtype(session: Session, sub_id: int | None):
    """Bränsleenhet (FuelUnit) för kategorin som en grad tillhör, eller None."""
    if not sub_id:
        return None
    sub = session.get(FuelSubType, sub_id)
    if not sub:
        return None
    ft = session.get(FuelType, sub.fuel_type_id)
    return ft.unit if ft else None


def subtype_label(session: Session, sub_id: int | None) -> str | None:
    """'Bensin 95 oktan' för en grad-id, eller None."""
    if not sub_id:
        return None
    sub = session.get(FuelSubType, sub_id)
    if not sub:
        return None
    ft = session.get(FuelType, sub.fuel_type_id)
    return f"{ft.name} {sub.name}" if ft else sub.name
