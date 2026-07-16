from datetime import date as date_type
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import get_current_user
from app.modules.analytics import service
from app.modules.analytics.schemas import ByCategoryOut, MonthlyOut
from app.modules.users.models import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/monthly", response_model=MonthlyOut)
def monthly(
    months: int = Query(12, ge=1, le=60),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.monthly(db, user, months)


@router.get("/by-category", response_model=ByCategoryOut)
def by_category(
    kind: Literal["income", "expense"] = "expense",
    date_from: date_type | None = Query(None, alias="from"),
    date_to: date_type | None = Query(None, alias="to"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return service.by_category(db, user, date_from, date_to, kind)


@router.get("/report")
def report(
    month: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pdf = service.report_pdf(db, user, month)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="reporte-{month}.pdf"'},
    )
