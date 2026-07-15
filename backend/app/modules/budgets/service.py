import uuid
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.budgets.models import Budget
from app.modules.budgets.schemas import BudgetIn, BudgetPatch
from app.modules.categories.models import Category
from app.modules.categories.service import get_category
from app.modules.transactions.models import Transaction


def _month_range(month: str) -> tuple[date, date]:
    """'YYYY-MM' → (primer día, primer día del mes siguiente)."""
    try:
        year, mon = int(month[:4]), int(month[5:7])
        start = date(year, mon, 1)
    except (ValueError, IndexError):
        raise HTTPException(status_code=400, detail="Mes inválido, formato YYYY-MM")
    end = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
    return start, end


def list_budgets(db: Session, user_id: uuid.UUID, month: str) -> list[Budget]:
    start, end = _month_range(month)
    budgets = db.scalars(select(Budget).where(Budget.user_id == user_id)).all()

    # gastado del mes por categoría (una sola query, luego se agrega por árbol)
    rows = db.execute(
        select(Transaction.category_id, func.sum(Transaction.amount))
        .where(
            Transaction.user_id == user_id,
            Transaction.kind == "expense",
            Transaction.date >= start,
            Transaction.date < end,
            Transaction.category_id.is_not(None),
        )
        .group_by(Transaction.category_id)
    )
    spent_by_category = {category_id: Decimal(total) for category_id, total in rows}
    children = db.execute(
        select(Category.parent_id, Category.id).where(
            Category.user_id == user_id, Category.parent_id.is_not(None)
        )
    ).all()
    children_of: dict[uuid.UUID, list[uuid.UUID]] = {}
    for parent_id, child_id in children:
        children_of.setdefault(parent_id, []).append(child_id)

    for budget in budgets:
        tree = [budget.category_id, *children_of.get(budget.category_id, [])]
        budget.spent = sum((spent_by_category.get(c, Decimal("0")) for c in tree), Decimal("0"))
    return list(budgets)


def create_budget(db: Session, user_id: uuid.UUID, data: BudgetIn) -> Budget:
    category = get_category(db, user_id, data.category_id)
    if category.kind != "expense":
        raise HTTPException(status_code=400, detail="Solo se presupuestan categorías de gasto")
    exists = db.scalar(
        select(Budget).where(Budget.user_id == user_id, Budget.category_id == data.category_id)
    )
    if exists:
        raise HTTPException(status_code=409, detail="La categoría ya tiene presupuesto")
    budget = Budget(user_id=user_id, **data.model_dump())
    db.add(budget)
    db.commit()
    db.refresh(budget)
    budget.spent = Decimal("0")
    return budget


def update_budget(
    db: Session, user_id: uuid.UUID, budget_id: uuid.UUID, data: BudgetPatch
) -> Budget:
    budget = db.get(Budget, budget_id)
    if budget is None or budget.user_id != user_id:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    budget.amount = data.amount
    db.commit()
    db.refresh(budget)
    budget.spent = Decimal("0")  # el frontend refresca la lista completa con el mes
    return budget


def delete_budget(db: Session, user_id: uuid.UUID, budget_id: uuid.UUID) -> None:
    budget = db.get(Budget, budget_id)
    if budget is None or budget.user_id != user_id:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    db.delete(budget)
    db.commit()
