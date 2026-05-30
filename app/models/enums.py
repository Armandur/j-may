"""Delade enums. Lagras som strängar i SQLite (sa_type=String)."""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"


class DistanceUnit(StrEnum):
    KILOMETERS = "km"
    MILES = "mi"


class FuelUnit(StrEnum):
    LITRE = "litre"
    GALLON = "gallon"
    US_GALLON = "us_gallon"
    KILOGRAM = "kilogram"
    KILOWATT_HOUR = "kwh"


DISTANCE_UNIT_LABEL = {
    DistanceUnit.KILOMETERS: "km",
    DistanceUnit.MILES: "mi",
}

FUEL_UNIT_LABEL = {
    FuelUnit.LITRE: "liter",
    FuelUnit.GALLON: "gallon (UK)",
    FuelUnit.US_GALLON: "gallon (US)",
    FuelUnit.KILOGRAM: "kg",
    FuelUnit.KILOWATT_HOUR: "kWh",
}
