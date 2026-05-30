from datetime import datetime

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from app.models.enums import DistanceUnit, FuelUnit


class Vehicle(SQLModel, table=True):
    __tablename__ = "vehicles"

    id: int | None = Field(default=None, primary_key=True)
    nickname: str
    registration: str | None = None
    make: str | None = None
    model: str | None = None
    year_of_manufacture: int | None = None
    engine_size: float | None = None
    # Standardbränsle för bilen - förväljs på nya tankningar. Bränsleenheten
    # härleds från grad-ens kategori när detta sätts.
    default_fuel_sub_type_id: int | None = Field(default=None, foreign_key="fuel_sub_types.id")
    fuel_unit: FuelUnit = Field(default=FuelUnit.LITRE, sa_type=String)
    distance_unit: DistanceUnit = Field(default=DistanceUnit.KILOMETERS, sa_type=String)
    # Fordonsfärg som hex (#rrggbb) och uppladdad bild (filnamn under uploads/vehicles/).
    color: str | None = None
    image_filename: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserVehicle(SQLModel, table=True):
    """Länktabell user<->vehicle. is_owner skiljer ägare från medåkare."""

    __tablename__ = "user_vehicles"

    user_id: int = Field(foreign_key="users.id", primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", primary_key=True)
    is_owner: bool = Field(default=False)
