"""Rimlighetskontroll av inmatade tanknings-/utgiftsvärden mot historik.

Returnerar mjuka varningar (strängar) - aldrig hårda fel. Användaren får
bekräfta och spara ändå, eftersom avvikelser kan vara legitima (mätarbyte,
släpkörning, dunktankning)."""

from sqlmodel import Session, select

from app.models import Expense, Fillup, Vehicle
from app.services.stats import vehicle_stats

# Trösklar (medvetet generösa - vi vill bara fånga troliga felskrivningar).
JUMP_ABS_MIN = 1500  # minsta absoluta hopp innan vi ens överväger varning
JUMP_FACTOR = 3.0  # hopp > X * snittavstånd
QTY_FACTOR = 1.8  # mängd > X * tidigare max
PRICE_HIGH = 2.0
PRICE_LOW = 0.5
CONS_HIGH = 2.0
CONS_LOW = 0.3


def fillup_warnings(
    session: Session,
    vehicle: Vehicle,
    *,
    odo_reading: int,
    fuel_quantity: float,
    per_unit_price: float,
    fillup_id: int | None = None,
) -> list[str]:
    others = [
        f
        for f in session.exec(
            select(Fillup).where(Fillup.vehicle_id == vehicle.id)
        ).all()
        if f.id != fillup_id
    ]
    warnings: list[str] = []
    if not others:
        return warnings

    odos = sorted({f.odo_reading for f in others})
    max_odo = odos[-1]

    if odo_reading < max_odo:
        warnings.append(
            f"Mätarställningen ({odo_reading}) är lägre än tidigare högsta ({max_odo}). "
            "Kontrollera att du inte skrivit fel."
        )

    below = [o for o in odos if o <= odo_reading]
    prev_odo = below[-1] if below else None
    if prev_odo is not None and odo_reading > prev_odo:
        jump = odo_reading - prev_odo
        avg_gap = (odos[-1] - odos[0]) / (len(odos) - 1) if len(odos) >= 2 else jump
        if jump > max(JUMP_FACTOR * avg_gap, JUMP_ABS_MIN):
            warnings.append(
                f"Stort hopp sedan förra mätarställningen: {jump} (snitt ~{round(avg_gap)})."
            )
        if fuel_quantity and jump > 0:
            inst = fuel_quantity / jump * 100
            avg = vehicle_stats(session, vehicle.id).avg_consumption
            if avg:
                if inst > avg * CONS_HIGH:
                    warnings.append(
                        "Förbrukningen för den här tankningen verkar ovanligt hög "
                        "jämfört med bilens snitt."
                    )
                elif inst < avg * CONS_LOW:
                    warnings.append(
                        "Förbrukningen för den här tankningen verkar ovanligt låg "
                        "jämfört med bilens snitt."
                    )

    max_qty = max(f.fuel_quantity for f in others)
    if fuel_quantity and max_qty and fuel_quantity > max_qty * QTY_FACTOR:
        warnings.append(f"Mängden ({fuel_quantity}) är ovanligt stor (tidigare max {max_qty}).")

    prices = [f.per_unit_price for f in others if f.per_unit_price]
    if per_unit_price and prices:
        avg_p = sum(prices) / len(prices)
        if per_unit_price > avg_p * PRICE_HIGH or per_unit_price < avg_p * PRICE_LOW:
            warnings.append(
                f"Priset ({per_unit_price}) avviker mycket från snittet ({avg_p:.2f})."
            )

    return warnings


def expense_warnings(
    session: Session,
    vehicle: Vehicle,
    *,
    odo_reading: int | None,
    expense_id: int | None = None,
) -> list[str]:
    if odo_reading is None:
        return []
    odos = [
        e.odo_reading
        for e in session.exec(select(Expense).where(Expense.vehicle_id == vehicle.id)).all()
        if e.id != expense_id and e.odo_reading is not None
    ]
    odos += [
        f.odo_reading
        for f in session.exec(select(Fillup).where(Fillup.vehicle_id == vehicle.id)).all()
    ]
    if odos and odo_reading < max(odos):
        return [
            f"Mätarställningen ({odo_reading}) är lägre än tidigare högsta ({max(odos)}). "
            "Kontrollera att du inte skrivit fel."
        ]
    return []
