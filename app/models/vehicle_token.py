import secrets
from datetime import datetime

from sqlmodel import Field, SQLModel


def _new_token() -> str:
    return secrets.token_urlsafe(16)


class VehicleAccessToken(SQLModel, table=True):
    """QR-token för snabb, scope-begränsad inloggning till EN bil. Ger bara
    rätt att logga tankning för den bilen - inte full kontoåtkomst. En
    utskriven QR är en bearer-token, så den är revokerbar per bil."""

    __tablename__ = "vehicle_access_tokens"

    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", index=True)
    created_by: int = Field(foreign_key="users.id")
    token: str = Field(default_factory=_new_token, unique=True, index=True)
    label: str | None = None
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
