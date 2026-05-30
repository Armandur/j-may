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


class ConsumptionUnit(StrEnum):
    """Hur förbrukning visas. Beräkningen är alltid enhet/100km internt;
    detta styr bara presentationen."""

    L_PER_100KM = "l_per_100km"
    L_PER_MIL = "l_per_mil"  # svensk mil = 10 km, dvs värdet/10


# Faktor att dela enhet/100km med, samt antal decimaler vid visning.
CONSUMPTION_UNIT_FACTOR = {
    ConsumptionUnit.L_PER_100KM: 1.0,
    ConsumptionUnit.L_PER_MIL: 10.0,
}
CONSUMPTION_UNIT_DECIMALS = {
    ConsumptionUnit.L_PER_100KM: 1,
    ConsumptionUnit.L_PER_MIL: 2,
}
# Suffix per kategori-enhet. {fuel_unit_label} ersätts i visningskoden.
CONSUMPTION_UNIT_SUFFIX = {
    ConsumptionUnit.L_PER_100KM: "/100",  # följs av distansenhet (km/mi)
    ConsumptionUnit.L_PER_MIL: "/mil",
}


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

# Kort form som används i förbrukningsetiketter, t.ex. "l/mil", "kWh/100km".
FUEL_UNIT_SHORT = {
    FuelUnit.LITRE: "l",
    FuelUnit.GALLON: "gal",
    FuelUnit.US_GALLON: "gal",
    FuelUnit.KILOGRAM: "kg",
    FuelUnit.KILOWATT_HOUR: "kWh",
}
