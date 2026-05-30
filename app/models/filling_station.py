from datetime import datetime

from sqlmodel import Field, SQLModel


class FillingStation(SQLModel, table=True):
    __tablename__ = "filling_stations"

    id: int | None = Field(default=None, primary_key=True)
    name: str
    latitude: float
    longitude: float
    brand: str | None = None
    # Fylls i senare när vi matchar mot OpenStreetMap (Overpass amenity=fuel).
    osm_id: str | None = None
    created_by: int | None = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
