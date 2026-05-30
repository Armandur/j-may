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
    fuel_unit: FuelUnit = Field(default=FuelUnit.LITRE, sa_type=String)
    distance_unit: DistanceUnit = Field(default=DistanceUnit.KILOMETERS, sa_type=String)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserVehicle(SQLModel, table=True):
    """Länktabell user<->vehicle. is_owner skiljer ägare från medåkare."""

    __tablename__ = "user_vehicles"

    user_id: int = Field(foreign_key="users.id", primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", primary_key=True)
    is_owner: bool = Field(default=False)
