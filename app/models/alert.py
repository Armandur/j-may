from datetime import date, datetime

from sqlmodel import Field, SQLModel


class VehicleAlert(SQLModel, table=True):
    """Service-påminnelse per bil. Utlöses på distans (var X km), tid (var X
    månader) eller ett fast engångsdatum. Förfallostatus beräknas vid
    sidladdning - ingen bakgrundsschemaläggare."""

    __tablename__ = "vehicle_alerts"

    id: int | None = Field(default=None, primary_key=True)
    vehicle_id: int = Field(foreign_key="vehicles.id", index=True)
    title: str
    notes: str | None = None

    # Återkommande intervall (None = ingen sådan utlösare).
    distance_interval: int | None = None  # i bilens distansenhet
    month_interval: int | None = None

    # Nästa förfallotröskel - jämförs mot aktuell odometer/datum.
    next_due_odo: int | None = None
    next_due_date: date | None = None

    is_recurring: bool = Field(default=True)
    is_active: bool = Field(default=True)
    created_by: int | None = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
