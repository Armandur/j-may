from datetime import datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from app.deps import get_session, require_auth, verify_csrf
from app.models import Expense, User, Vehicle
from app.services import validation as valsvc
from app.services import vehicles as vsvc
from app.templates_setup import flash, render

router = APIRouter()

# Förslag i datalist, inte tvingande - användaren kan skriva fritt.
EXPENSE_TYPE_SUGGESTIONS = [
    "Service",
    "Reparation",
    "Försäkring",
    "Skatt",
    "Besiktning",
    "Däck",
    "Parkering",
    "Böter",
    "Tvätt",
    "Övrigt",
]


def _require_access(session: Session, user: User, vehicle_id: int) -> Vehicle:
    vehicle = session.get(Vehicle, vehicle_id)
    if not vehicle or not vsvc.user_can_access(session, user, vehicle_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bilen finns inte")
    return vehicle


def _parse_date(value: str) -> datetime:
    value = value.strip()
    if not value:
        return datetime.utcnow()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return datetime.utcnow()


@router.get("/vehicles/{vehicle_id}/expenses")
async def list_expenses(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_access(session, user, vehicle_id)
    expenses = session.exec(
        select(Expense).where(Expense.vehicle_id == vehicle_id).order_by(Expense.date.desc())
    ).all()
    return render(
        request,
        "expenses/list.html",
        {"vehicle": vehicle, "expenses": expenses},
        user=user,
    )


@router.get("/vehicles/{vehicle_id}/expenses/new")
async def new_expense(
    request: Request,
    vehicle_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    vehicle = _require_access(session, user, vehicle_id)
    return render(
        request,
        "expenses/form.html",
        {
            "vehicle": vehicle,
            "expense": None,
            "form_action": f"/vehicles/{vehicle_id}/expenses",
            "type_suggestions": EXPENSE_TYPE_SUGGESTIONS,
            "today": datetime.now().strftime("%Y-%m-%dT%H:%M"),
        },
        user=user,
    )


@router.post("/vehicles/{vehicle_id}/expenses")
async def create_expense(
    request: Request,
    vehicle_id: int,
    date: str = Form(""),
    amount: float = Form(...),
    expense_type: str = Form("Övrigt"),
    odo_reading: str = Form(""),
    comments: str = Form(""),
    confirmed: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    vehicle = _require_access(session, user, vehicle_id)
    odo = int(odo_reading) if odo_reading.strip() else None
    expense = Expense(
        vehicle_id=vehicle_id,
        user_id=user.id,
        date=_parse_date(date),
        amount=amount,
        expense_type=expense_type.strip() or "Övrigt",
        odo_reading=odo,
        comments=comments.strip() or None,
        currency=user.currency,
    )

    warnings = valsvc.expense_warnings(session, vehicle, odo_reading=odo)
    if warnings and not confirmed:
        return render(
            request,
            "expenses/form.html",
            {
                "vehicle": vehicle,
                "expense": expense,
                "form_action": f"/vehicles/{vehicle_id}/expenses",
                "type_suggestions": EXPENSE_TYPE_SUGGESTIONS,
                "today": date or datetime.now().strftime("%Y-%m-%dT%H:%M"),
                "warnings": warnings,
            },
            user=user,
        )

    session.add(expense)
    session.commit()
    flash(request, "Utgift sparad", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}/expenses", status_code=302)


@router.get("/expenses/{expense_id}/edit")
async def edit_expense(
    request: Request,
    expense_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
):
    expense = session.get(Expense, expense_id)
    if not expense:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utgiften finns inte")
    vehicle = _require_access(session, user, expense.vehicle_id)
    return render(
        request,
        "expenses/form.html",
        {
            "vehicle": vehicle,
            "expense": expense,
            "form_action": f"/expenses/{expense_id}/edit",
            "type_suggestions": EXPENSE_TYPE_SUGGESTIONS,
            "today": expense.date.strftime("%Y-%m-%dT%H:%M"),
        },
        user=user,
    )


@router.post("/expenses/{expense_id}/edit")
async def update_expense(
    request: Request,
    expense_id: int,
    date: str = Form(""),
    amount: float = Form(...),
    expense_type: str = Form("Övrigt"),
    odo_reading: str = Form(""),
    comments: str = Form(""),
    confirmed: bool = Form(False),
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    expense = session.get(Expense, expense_id)
    if not expense:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utgiften finns inte")
    vehicle = _require_access(session, user, expense.vehicle_id)
    odo = int(odo_reading) if odo_reading.strip() else None

    warnings = valsvc.expense_warnings(session, vehicle, odo_reading=odo, expense_id=expense_id)
    if warnings and not confirmed:
        preview = Expense(
            vehicle_id=expense.vehicle_id,
            user_id=expense.user_id,
            date=_parse_date(date),
            amount=amount,
            expense_type=expense_type.strip() or "Övrigt",
            odo_reading=odo,
            comments=comments.strip() or None,
        )
        return render(
            request,
            "expenses/form.html",
            {
                "vehicle": vehicle,
                "expense": preview,
                "form_action": f"/expenses/{expense_id}/edit",
                "type_suggestions": EXPENSE_TYPE_SUGGESTIONS,
                "today": date or expense.date.strftime("%Y-%m-%dT%H:%M"),
                "warnings": warnings,
            },
            user=user,
        )

    expense.date = _parse_date(date)
    expense.amount = amount
    expense.expense_type = expense_type.strip() or "Övrigt"
    expense.odo_reading = odo
    expense.comments = comments.strip() or None
    session.add(expense)
    session.commit()
    flash(request, "Utgift uppdaterad", "success")
    return RedirectResponse(f"/vehicles/{expense.vehicle_id}/expenses", status_code=302)


@router.post("/expenses/{expense_id}/delete")
async def delete_expense(
    request: Request,
    expense_id: int,
    user: User = Depends(require_auth),
    session: Session = Depends(get_session),
    _: None = Depends(verify_csrf),
):
    expense = session.get(Expense, expense_id)
    if not expense:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utgiften finns inte")
    vehicle_id = expense.vehicle_id
    _require_access(session, user, vehicle_id)
    session.delete(expense)
    session.commit()
    flash(request, "Utgift borttagen", "success")
    return RedirectResponse(f"/vehicles/{vehicle_id}/expenses", status_code=302)
