"""Bygger dataserier för Chart.js-visualiseringar.

Punkter använder numeriskt x = epoch-ms så vi slipper Chart.js tidsadapter;
x-axeln formateras till datum i klienten."""

from sqlmodel import Session, select

from app.models import Expense, Fillup, Vehicle
from app.models.enums import ConsumptionUnit
from app.services.stats import _consumption_per_fillup
from app.services.units import consumption_factor

# Palett som fallback när bilen saknar egen färg.
_PALETTE = ["#0d6efd", "#dc3545", "#198754", "#fd7e14", "#6f42c1", "#20c997", "#d63384"]


def _epoch_ms(dt) -> int:
    return int(dt.timestamp() * 1000)


def consumption_points(
    session: Session, vehicle_id: int, unit=ConsumptionUnit.L_PER_100KM
) -> list[dict]:
    """[{x: epoch_ms, y: förbrukning}] för tankningar med beräknad förbrukning,
    skalad till angiven visningsenhet."""
    fillups = list(
        session.exec(
            select(Fillup).where(Fillup.vehicle_id == vehicle_id).order_by(Fillup.odo_reading)
        ).all()
    )
    cons = _consumption_per_fillup(fillups)
    factor = consumption_factor(unit)
    points = [
        {"x": _epoch_ms(f.date), "y": round(cons[f.id] / factor, 3)}
        for f in fillups
        if f.id in cons
    ]
    points.sort(key=lambda p: p["x"])
    return points


def price_points(session: Session, vehicle_id: int) -> list[dict]:
    """[{x, y: pris per enhet}] för tankningar med pris > 0."""
    fillups = session.exec(
        select(Fillup).where(Fillup.vehicle_id == vehicle_id).order_by(Fillup.date)
    ).all()
    return [
        {"x": _epoch_ms(f.date), "y": round(f.per_unit_price, 2)}
        for f in fillups
        if f.per_unit_price
    ]


def monthly_costs(session: Session, vehicle_id: int) -> dict:
    """Månadsvis bränsle- och övriga kostnader. {labels, fuel, expense}."""
    fillups = session.exec(select(Fillup).where(Fillup.vehicle_id == vehicle_id)).all()
    expenses = session.exec(select(Expense).where(Expense.vehicle_id == vehicle_id)).all()

    fuel: dict[str, float] = {}
    exp: dict[str, float] = {}
    for f in fillups:
        key = f.date.strftime("%Y-%m")
        fuel[key] = fuel.get(key, 0.0) + f.total_amount
    for e in expenses:
        key = e.date.strftime("%Y-%m")
        exp[key] = exp.get(key, 0.0) + e.amount

    labels = sorted(set(fuel) | set(exp))
    return {
        "labels": labels,
        "fuel": [round(fuel.get(m, 0.0), 0) for m in labels],
        "expense": [round(exp.get(m, 0.0), 0) for m in labels],
    }


def consumption_datasets(
    session: Session, vehicles: list[Vehicle], unit=ConsumptionUnit.L_PER_100KM
) -> list[dict]:
    """En dataset per bil för det generella diagrammet på startsidan.
    Bara bilar med minst en beräknad förbrukningspunkt tas med."""
    datasets = []
    for i, v in enumerate(vehicles):
        points = consumption_points(session, v.id, unit)
        if not points:
            continue
        color = v.color or _PALETTE[i % len(_PALETTE)]
        datasets.append(
            {
                "label": v.nickname,
                "data": points,
                "borderColor": color,
                "backgroundColor": color,
                "tension": 0.2,
            }
        )
    return datasets
