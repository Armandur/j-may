"""Service-påminnelser: beräkna förfallostatus och nästa tröskel."""

import calendar
from dataclasses import dataclass
from datetime import date

from sqlmodel import Session, select

from app.models import VehicleAlert

# Hur nära en påminnelse får vara innan den räknas som "snart".
SOON_DISTANCE = 200  # i bilens distansenhet
SOON_DAYS = 14


def add_months(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


@dataclass
class AlertStatus:
    state: str  # ok | soon | overdue
    label: str


def alert_status(
    alert: VehicleAlert, current_odo: int | None, today: date, dist_label: str
) -> AlertStatus:
    """Värsta tillståndet av distans- och tidsutlösaren, med en kort etikett
    för den mest brådskande."""
    candidates: list[tuple[int, str]] = []  # (rank, label), rank: 0 ok, 1 soon, 2 overdue

    if alert.next_due_odo is not None and current_odo is not None:
        rem = alert.next_due_odo - current_odo
        if rem <= 0:
            candidates.append((2, f"{abs(rem)} {dist_label} försenad"))
        elif rem <= SOON_DISTANCE:
            candidates.append((1, f"om {rem} {dist_label}"))
        else:
            candidates.append((0, f"om {rem} {dist_label}"))

    if alert.next_due_date is not None:
        days = (alert.next_due_date - today).days
        if days < 0:
            candidates.append((2, f"{abs(days)} dagar försenad"))
        elif days <= SOON_DAYS:
            candidates.append((1, f"om {days} dagar"))
        else:
            candidates.append((0, f"{alert.next_due_date.isoformat()} (om {days} dagar)"))

    if not candidates:
        return AlertStatus("ok", "-")
    candidates.sort(key=lambda c: -c[0])
    rank, label = candidates[0]
    return AlertStatus({0: "ok", 1: "soon", 2: "overdue"}[rank], label)


def active_alerts(session: Session, vehicle_id: int) -> list[VehicleAlert]:
    return list(
        session.exec(
            select(VehicleAlert)
            .where(VehicleAlert.vehicle_id == vehicle_id)
            .where(VehicleAlert.is_active)
            .order_by(VehicleAlert.title)
        ).all()
    )


def overdue_count(session: Session, vehicle_id: int, current_odo: int | None) -> int:
    today = date.today()
    n = 0
    for a in active_alerts(session, vehicle_id):
        if alert_status(a, current_odo, today, "").state == "overdue":
            n += 1
    return n


def complete(alert: VehicleAlert, current_odo: int | None, today: date) -> None:
    """Markera utförd: räkna fram nästa tröskel (återkommande) eller stäng av."""
    if not alert.is_recurring:
        alert.is_active = False
        return
    if alert.distance_interval and current_odo is not None:
        alert.next_due_odo = current_odo + alert.distance_interval
    if alert.month_interval:
        alert.next_due_date = add_months(today, alert.month_interval)
