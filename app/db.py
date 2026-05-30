from collections.abc import Iterator

from loguru import logger
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

# Importera alla modeller så SQLModel.metadata känner till dem.
from app.models import (  # noqa: F401
    AppSetting,
    Expense,
    Fillup,
    FillingStation,
    FuelSubType,
    FuelType,
    StationChain,
    User,
    UserVehicle,
    Vehicle,
    VehicleAccessToken,
    VehicleAlert,
)

engine = create_engine(
    settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {},
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_pragmas(dbapi_connection, _connection_record):
    """Aktivera foreign keys och WAL för bättre concurrency på SQLite."""
    if "sqlite" not in settings.database_url:
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def init_db() -> None:
    """Skapar tabeller om de saknas. Idempotent."""
    settings.ensure_dirs()
    SQLModel.metadata.create_all(engine)
    _ensure_column_guards()
    logger.info("Databas initialiserad: {}", settings.database_url)


def _ensure_column_guards() -> None:
    """ALTER TABLE-guards för kolumner som tillkommer efter att prod-data finns.
    SQLite saknar IF NOT EXISTS för ADD COLUMN, så vi kollar PRAGMA först.
    Nya kolumner läggs till här när modellerna utökas mellan releaser."""
    if "sqlite" not in settings.database_url:
        return

    additions: dict[str, list[tuple[str, str]]] = {
        "vehicles": [
            ("default_fuel_sub_type_id", "INTEGER REFERENCES fuel_sub_types(id)"),
            ("color", "VARCHAR"),
            ("image_filename", "VARCHAR"),
        ],
        "users": [
            ("consumption_unit", "VARCHAR DEFAULT 'l_per_mil'"),
        ],
        "fillups": [
            ("filling_station_id", "INTEGER REFERENCES filling_stations(id)"),
        ],
        "filling_stations": [
            ("chain_id", "INTEGER REFERENCES station_chains(id)"),
        ],
    }

    with engine.begin() as conn:
        for table, columns in additions.items():
            existing = {
                row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
            }
            if not existing:
                continue  # tabellen finns inte alls
            for col_name, col_def in columns:
                if col_name in existing:
                    continue
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")
                logger.info("ALTER TABLE {} ADD COLUMN {}", table, col_name)


def reset_db() -> None:
    """Raderar databasfilen och återskapar från modellerna. Endast SQLite."""
    if "sqlite" not in settings.database_url:
        raise RuntimeError("reset_db stödjer bara SQLite.")

    db_path = settings.database_path
    for suffix in ("", "-journal", "-wal", "-shm"):
        candidate = db_path.with_name(db_path.name + suffix) if suffix else db_path
        if candidate.exists():
            candidate.unlink()
            logger.info("Raderade {}", candidate)

    init_db()
