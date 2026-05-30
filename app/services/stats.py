"""Förbruknings- och kostnadsberäkning per bil.

Förbrukning beräknas full-till-full: mellan två tankningar med full tank
är förbrukad mängd = summan av allt bränsle som tankats efter den förra
fulltankningen till och med den nuvarande. Intervall där en tankning
missats (has_missed_fillup) hoppas över."""

from dataclasses import dataclass

from sqlmodel import Session, select

from app.models import Expense, Fillup
from app.models.enums import DistanceUnit


@dataclass
class VehicleStats:
    fillup_count: int = 0
    expense_count: int = 0
    total_fuel: float = 0.0
    total_fuel_cost: float = 0.0
    total_expense_cost: float = 0.0
    distance: int = 0
    latest_odo: int | None = None
    avg_consumption: float | None = None  # enhet/100km eller mpg beroende på distance_unit
    cost_per_distance: float | None = None  # valuta per km/mi

    @property
    def total_cost(self) -> float:
        return self.total_fuel_cost + self.total_expense_cost


def _consumption_per_fillup(fillups: list[Fillup]) -> dict[int, float]:
    """fillup.id -> förbrukning (mängd per 100 distansenheter) för tankningar
    som avslutar ett giltigt full-till-full-intervall."""
    out: dict[int, float] = {}
    prev_full_odo: int | None = None
    accum = 0.0
    missed = False
    for f in fillups:
        if f.has_missed_fillup:
            missed = True
        accum += f.fuel_quantity
        if f.is_tank_full:
            if prev_full_odo is not None and not missed and f.odo_reading > prev_full_odo:
                dist = f.odo_reading - prev_full_odo
                out[f.id] = accum / dist * 100
            prev_full_odo = f.odo_reading
            accum = 0.0
            missed = False
    return out


def _avg_consumption(fillups: list[Fillup]) -> float | None:
    """Viktat medel: total bränslemängd i giltiga intervall / total sträcka."""
    total_fuel = 0.0
    total_dist = 0
    prev_full_odo: int | None = None
    accum = 0.0
    missed = False
    for f in fillups:
        if f.has_missed_fillup:
            missed = True
        accum += f.fuel_quantity
        if f.is_tank_full:
            if prev_full_odo is not None and not missed and f.odo_reading > prev_full_odo:
                total_fuel += accum
                total_dist += f.odo_reading - prev_full_odo
            prev_full_odo = f.odo_reading
            accum = 0.0
            missed = False
    if total_dist <= 0:
        return None
    return total_fuel / total_dist * 100


def fillup_consumptions(session: Session, vehicle_id: int) -> dict[int, float]:
    fillups = list(
        session.exec(
            select(Fillup).where(Fillup.vehicle_id == vehicle_id).order_by(Fillup.odo_reading)
        ).all()
    )
    return _consumption_per_fillup(fillups)


def vehicle_stats(session: Session, vehicle_id: int) -> VehicleStats:
    fillups = list(
        session.exec(
            select(Fillup).where(Fillup.vehicle_id == vehicle_id).order_by(Fillup.odo_reading)
        ).all()
    )
    expenses = list(
        session.exec(select(Expense).where(Expense.vehicle_id == vehicle_id)).all()
    )

    s = VehicleStats()
    s.fillup_count = len(fillups)
    s.expense_count = len(expenses)
    s.total_fuel = sum(f.fuel_quantity for f in fillups)
    s.total_fuel_cost = sum(f.total_amount for f in fillups)
    s.total_expense_cost = sum(e.amount for e in expenses)

    odos = [f.odo_reading for f in fillups] + [
        e.odo_reading for e in expenses if e.odo_reading
    ]
    if odos:
        s.latest_odo = max(odos)
        s.distance = max(odos) - min(odos)

    s.avg_consumption = _avg_consumption(fillups)
    if s.distance > 0:
        s.cost_per_distance = s.total_cost / s.distance
    return s


def consumption_unit_label(distance_unit: DistanceUnit, fuel_unit_label: str) -> str:
    if distance_unit == DistanceUnit.MILES:
        return f"{fuel_unit_label}/100mi"
    return f"{fuel_unit_label}/100km"
