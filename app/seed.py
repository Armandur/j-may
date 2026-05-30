"""Skapar initial admin-användare vid uppstart om INITIAL_ADMIN_* är satt."""

from loguru import logger
from sqlmodel import Session, select

from app.auth import create_user
from app.config import settings
from app.db import engine
from app.models import FuelSubType, FuelType, User
from app.models.enums import FuelUnit, Role

# Svenska standardbränslen: (kategori, enhet, [grader])
_DEFAULT_FUELS: list[tuple[str, FuelUnit, list[str]]] = [
    ("Bensin", FuelUnit.LITRE, ["95 oktan", "98 oktan"]),
    ("Diesel", FuelUnit.LITRE, ["Diesel", "Diesel vinter"]),
    ("E85", FuelUnit.LITRE, ["E85"]),
    ("HVO", FuelUnit.LITRE, ["HVO100"]),
    ("El", FuelUnit.KILOWATT_HOUR, ["El"]),
    ("Fordonsgas", FuelUnit.KILOGRAM, ["CNG", "Biogas"]),
]


def seed_initial_admin() -> None:
    if not settings.initial_admin_username or not settings.initial_admin_password:
        return
    with Session(engine) as session:
        existing = session.exec(
            select(User).where(User.username == settings.initial_admin_username)
        ).first()
        if existing:
            return
        create_user(
            session,
            username=settings.initial_admin_username,
            password=settings.initial_admin_password,
            role=Role.ADMIN,
            must_change_password=True,
        )
        logger.info("Skapade initial admin: {}", settings.initial_admin_username)


def seed_fuel_types() -> None:
    """Lägg in svenska standardbränslen om tabellen är tom. Idempotent."""
    with Session(engine) as session:
        if session.exec(select(FuelType)).first():
            return
        for order, (name, unit, grades) in enumerate(_DEFAULT_FUELS):
            ft = FuelType(name=name, unit=unit, sort_order=order)
            session.add(ft)
            session.commit()
            session.refresh(ft)
            for g_order, grade in enumerate(grades):
                session.add(
                    FuelSubType(fuel_type_id=ft.id, name=grade, sort_order=g_order)
                )
        session.commit()
        logger.info("Seedade {} bränslekategorier", len(_DEFAULT_FUELS))
