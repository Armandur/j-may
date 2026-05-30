"""CLI-verktyg: db-init, reset, skapa användare."""

import typer
from sqlmodel import Session

from app.auth import create_user
from app.db import engine, init_db, reset_db
from app.models.enums import Role

app = typer.Typer(help="James May - administrationsverktyg")


@app.command("init-db")
def cmd_init_db() -> None:
    """Skapa tabeller om de saknas."""
    init_db()
    typer.echo("Databas initialiserad")


@app.command("reset-db")
def cmd_reset_db(
    yes: bool = typer.Option(False, "--yes", help="Bekräfta radering utan prompt"),
) -> None:
    """Radera och återskapa databasen (förstör all data)."""
    if not yes:
        typer.confirm("Detta raderar ALL data. Fortsätta?", abort=True)
    reset_db()
    typer.echo("Databas återställd")


@app.command("create-user")
def cmd_create_user(
    username: str,
    password: str,
    admin: bool = typer.Option(False, "--admin", help="Skapa som admin"),
) -> None:
    """Skapa en ny användare."""
    init_db()
    with Session(engine) as session:
        user = create_user(
            session,
            username=username,
            password=password,
            role=Role.ADMIN if admin else Role.USER,
            must_change_password=True,
        )
    typer.echo(f"Skapade användare #{user.id} ({user.username}, {user.role})")


if __name__ == "__main__":
    app()
