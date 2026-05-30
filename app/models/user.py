from datetime import datetime

from sqlalchemy import String
from sqlmodel import Field, SQLModel

from app.models.enums import ConsumptionUnit, DistanceUnit, Role


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    email: str | None = None
    password_hash: str
    role: Role = Field(default=Role.USER, sa_type=String)

    # Användarpreferenser - används som default på nya tankningar/utgifter.
    currency: str = Field(default="SEK")
    distance_unit: DistanceUnit = Field(default=DistanceUnit.KILOMETERS, sa_type=String)
    # Hur förbrukning visas. l/mil är default (svensk standard).
    consumption_unit: ConsumptionUnit = Field(
        default=ConsumptionUnit.L_PER_MIL, sa_type=String
    )
    date_format: str = Field(default="%Y-%m-%d")

    must_change_password: bool = Field(default=False)
    # Hashad PIN för QR-/kioskflöde i bilen (Fas 5). None = ej satt.
    pin_hash: str | None = None

    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login_at: datetime | None = None

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN
