"""Fordonsåtkomst: vilka bilar en användare ser, delning och behörighet."""

from sqlmodel import Session, select

from app.models import User, UserVehicle, Vehicle


def vehicles_for_user(session: Session, user: User) -> list[Vehicle]:
    """Bilar användaren har åtkomst till (admin ser alla)."""
    if user.is_admin:
        return list(session.exec(select(Vehicle).order_by(Vehicle.nickname)).all())
    rows = session.exec(
        select(Vehicle)
        .join(UserVehicle, UserVehicle.vehicle_id == Vehicle.id)
        .where(UserVehicle.user_id == user.id)
        .order_by(Vehicle.nickname)
    ).all()
    return list(rows)


def link_for(session: Session, user_id: int, vehicle_id: int) -> UserVehicle | None:
    return session.exec(
        select(UserVehicle)
        .where(UserVehicle.user_id == user_id)
        .where(UserVehicle.vehicle_id == vehicle_id)
    ).first()


def user_can_access(session: Session, user: User, vehicle_id: int) -> bool:
    if user.is_admin:
        return True
    return link_for(session, user.id, vehicle_id) is not None


def user_is_owner(session: Session, user: User, vehicle_id: int) -> bool:
    if user.is_admin:
        return True
    link = link_for(session, user.id, vehicle_id)
    return bool(link and link.is_owner)


def members_of(session: Session, vehicle_id: int) -> list[tuple[User, bool]]:
    """Returnerar (user, is_owner) för alla som delar bilen."""
    rows = session.exec(
        select(User, UserVehicle.is_owner)
        .join(UserVehicle, UserVehicle.user_id == User.id)
        .where(UserVehicle.vehicle_id == vehicle_id)
        .order_by(UserVehicle.is_owner.desc(), User.username)
    ).all()
    return [(u, owner) for u, owner in rows]


def add_member(
    session: Session, vehicle_id: int, user_id: int, *, is_owner: bool = False
) -> None:
    if link_for(session, user_id, vehicle_id):
        return
    session.add(UserVehicle(user_id=user_id, vehicle_id=vehicle_id, is_owner=is_owner))
    session.commit()


def remove_member(session: Session, vehicle_id: int, user_id: int) -> None:
    link = link_for(session, user_id, vehicle_id)
    if link:
        session.delete(link)
        session.commit()
