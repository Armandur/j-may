from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from app.deps import current_user, get_session
from app.models import User
from app.services import charts as chartsvc
from app.services import vehicles as vsvc
from app.templates_setup import render

router = APIRouter()


@router.get("/")
async def index(
    request: Request,
    user: User | None = Depends(current_user),
    session: Session = Depends(get_session),
):
    datasets = []
    if user:
        vehicles = vsvc.vehicles_for_user(session, user)
        datasets = chartsvc.consumption_datasets(session, vehicles, user.consumption_unit)
    return render(request, "index.html", {"consumption_datasets": datasets}, user=user)
