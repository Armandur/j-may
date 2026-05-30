from datetime import datetime

from sqlmodel import Field, SQLModel


class Expense(SQLModel, table=True):
    __tablename__ = "expenses"

    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", index=True)
    user_id: int = Field(foreign_key="users.id")
    date: datetime = Field(default_factory=datetime.utcnow, index=True)

    amount: float
    odo_reading: int | None = None
    expense_type: str = Field(default="Övrigt")
    comments: str | None = None
    source: str = Field(default="manual")
    currency: str = Field(default="SEK")
