from datetime import datetime

from sqlmodel import Field, SQLModel


class StationChain(SQLModel, table=True):
    """Kedja som stationer kan tillhöra, t.ex. Gulf, Circle K, OKQ8."""

    __tablename__ = "station_chains"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
