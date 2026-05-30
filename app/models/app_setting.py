from sqlmodel import Field, SQLModel


class AppSetting(SQLModel, table=True):
    """Enkel nyckel/värde-tabell för runtime-konfig (API-nyckel, modell).
    Env-värden används som fallback när nyckeln saknas eller är tom."""

    __tablename__ = "app_settings"

    key: str = Field(primary_key=True)
    value: str | None = None
