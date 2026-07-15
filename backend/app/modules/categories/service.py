import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.categories.models import Category
from app.modules.categories.schemas import CategoryIn, CategoryPatch
from app.modules.transactions.models import Transaction

# se siembran al registrarse; el usuario luego las edita a gusto
DEFAULT_CATEGORIES = (
    ("Salario", "income"),
    ("Otros ingresos", "income"),
    ("Alimentación", "expense"),
    ("Transporte", "expense"),
    ("Vivienda", "expense"),
    ("Servicios", "expense"),
    ("Salud", "expense"),
    ("Entretenimiento", "expense"),
    ("Compras", "expense"),
    ("Otros gastos", "expense"),
)


def get_or_create(db: Session, user_id: uuid.UUID, name: str, kind: str) -> Category:
    """Para categorías de sistema (ajustes de valor); las crea la primera vez que se usan."""
    category = db.scalar(
        select(Category).where(
            Category.user_id == user_id, Category.name == name, Category.kind == kind
        )
    )
    if category is None:
        category = Category(user_id=user_id, name=name, kind=kind)
        db.add(category)
        db.flush()
    return category


def seed_defaults(db: Session, user_id: uuid.UUID) -> None:
    db.add_all(Category(user_id=user_id, name=name, kind=kind) for name, kind in DEFAULT_CATEGORIES)


def list_categories(db: Session, user_id: uuid.UUID) -> list[Category]:
    return db.scalars(
        select(Category).where(Category.user_id == user_id).order_by(Category.kind, Category.name)
    ).all()


def get_category(db: Session, user_id: uuid.UUID, category_id: uuid.UUID) -> Category:
    category = db.get(Category, category_id)
    if category is None or category.user_id != user_id:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return category


def _validate_parent(
    db: Session, user_id: uuid.UUID, parent_id: uuid.UUID, kind: str, child_id: uuid.UUID | None
) -> None:
    parent = get_category(db, user_id, parent_id)
    if parent.kind != kind:
        raise HTTPException(status_code=400, detail="La categoría padre debe ser del mismo tipo")
    if parent.parent_id is not None or parent_id == child_id:
        raise HTTPException(status_code=400, detail="Solo se permite un nivel de subcategorías")


def create_category(db: Session, user_id: uuid.UUID, data: CategoryIn) -> Category:
    if data.parent_id is not None:
        _validate_parent(db, user_id, data.parent_id, data.kind, None)
    category = Category(user_id=user_id, **data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(
    db: Session, user_id: uuid.UUID, category_id: uuid.UUID, data: CategoryPatch
) -> Category:
    category = get_category(db, user_id, category_id)
    values = data.model_dump(exclude_unset=True)
    if values.get("parent_id") is not None:
        _validate_parent(db, user_id, values["parent_id"], category.kind, category.id)
    for field, value in values.items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, user_id: uuid.UUID, category_id: uuid.UUID) -> None:
    category = get_category(db, user_id, category_id)
    in_use = db.scalar(
        select(Transaction.id).where(Transaction.category_id == category_id).limit(1)
    )
    if in_use:
        raise HTTPException(status_code=409, detail="La categoría tiene transacciones asociadas")
    has_children = db.scalar(select(Category.id).where(Category.parent_id == category_id).limit(1))
    if has_children:
        raise HTTPException(status_code=409, detail="La categoría tiene subcategorías")
    db.delete(category)
    db.commit()
