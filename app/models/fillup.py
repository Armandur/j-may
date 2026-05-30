from datetime import datetime

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from app.models.enums import DistanceUnit, FuelUnit


class Fillup(SQLModel, table=True):
    __tablename__ = "fillups"

    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", index=True)
    user_id: int = Field(foreign_key="users.id")
    date: datetime = Field(default_factory=datetime.utcnow, index=True)

    fuel_sub_type_id: int | None = Field(default=None, foreign_key="fuel_sub_types.id")
    filling_station_id: int | None = Field(default=None, foreign_key="filling_stations.id")
    fuel_unit: FuelUnit = Field(default=FuelUnit.LITRE, sa_type=String)
    fuel_quantity: float
    per_unit_price: float
    total_amount: float
    odo_reading: int

    is_tank_full: bool = Field(default=True)
    has_missed_fillup: bool = Field(default=False)
    comments: str | None = None
    source: str = Field(default="manual")  # manual | scan
    currency: str = Field(default="SEK")
    distance_unit: DistanceUnit = Field(default=DistanceUnit.KILOMETERS, sa_type=String)
