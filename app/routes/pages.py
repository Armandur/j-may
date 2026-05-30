from fastapi import APIRouter, Depends, Request

from app.deps import current_user
from app.models import User
from app.templates_setup import render

router = APIRouter()


@router.get("/")
async def index(request: Request, user: User | None = Depends(current_user)):
    return render(request, "index.html", user=user)
