"""Visning av förbrukning enligt användarens valda enhet (l/100km eller l/mil)."""

from app.models.enums import (
    CONSUMPTION_UNIT_DECIMALS,
    CONSUMPTION_UNIT_FACTOR,
    CONSUMPTION_UNIT_SUFFIX,
    DISTANCE_UNIT_LABEL,
    FUEL_UNIT_SHORT,
    ConsumptionUnit,
    DistanceUnit,
    FuelUnit,
)


def _cu(unit) -> ConsumptionUnit:
    return ConsumptionUnit(unit) if unit else ConsumptionUnit.L_PER_MIL


def consumption_factor(unit) -> float:
    return CONSUMPTION_UNIT_FACTOR[_cu(unit)]


def consumption_value(value_per_100km, unit) -> float | None:
    """Skala om ett internt enhet/100km-värde till vald enhet."""
    if value_per_100km is None:
        return None
    return value_per_100km / consumption_factor(unit)


def fmt_consumption(value_per_100km, unit) -> str:
    """Formatera med rätt antal decimaler, eller '-' om värde saknas."""
    v = consumption_value(value_per_100km, unit)
    if v is None:
        return "-"
    return f"{v:.{CONSUMPTION_UNIT_DECIMALS[_cu(unit)]}f}"


def consumption_label(fuel_unit, distance_unit, consumption_unit) -> str:
    """Bygg etikett, t.ex. 'l/mil', 'l/100km', 'kWh/100km'."""
    short = FUEL_UNIT_SHORT.get(FuelUnit(fuel_unit), "l")
    cu = _cu(consumption_unit)
    suffix = CONSUMPTION_UNIT_SUFFIX[cu]
    if cu == ConsumptionUnit.L_PER_100KM:
        suffix = suffix + DISTANCE_UNIT_LABEL.get(DistanceUnit(distance_unit), "km")
    return short + suffix
