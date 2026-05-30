from sqlalchemy import String
from sqlmodel import Field, SQLModel

from app.models.enums import FuelUnit


class FuelType(SQLModel, table=True):
    """Bränslekategori, t.ex. Bensin, Diesel, El, E85, HVO."""

    __tablename__ = "fuel_types"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    unit: FuelUnit = Field(default=FuelUnit.LITRE, sa_type=String)
    sort_order: int = Field(default=0)
    is_active: bool = Field(default=True)


class FuelSubType(SQLModel, table=True):
    """Bränslegrad under en kategori, t.ex. 95 oktan, 98 oktan, HVO100."""

    __tablename__ = "fuel_sub_types"

    id: int | None = Field(default=None, primary_key=True)
    fuel_type_id: int = Field(foreign_key="fuel_types.id", index=True)
    name: str
    sort_order: int = Field(default=0)
    is_active: bool = Field(default=True)
