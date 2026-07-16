import uuid
from datetime import date, timedelta
from decimal import Decimal

from fpdf import FPDF
from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.budgets.service import _month_range
from app.modules.categories.models import Category
from app.modules.rates.service import convert, get_rates
from app.modules.transactions.models import Transaction
from app.modules.users.models import User

# ponytail: pagos de préstamo y ajustes de valor cuentan como flujo de caja normal
UNCATEGORIZED = "Sin categoría"
KIND_LABELS = {"income": "Ingreso", "expense": "Gasto", "transfer": "Transferencia"}


def monthly(db: Session, user: User, months: int) -> dict:
    rates, _ = get_rates(db)
    today = date.today()
    first = today.year * 12 + (today.month - 1) - (months - 1)
    start = date(first // 12, first % 12 + 1, 1)

    rows = db.execute(
        select(
            extract("year", Transaction.date),
            extract("month", Transaction.date),
            Transaction.kind,
            Transaction.currency,
            func.sum(Transaction.amount),
        )
        .where(
            Transaction.user_id == user.id,
            Transaction.kind != "transfer",
            Transaction.date >= start,
        )
        .group_by(
            extract("year", Transaction.date),
            extract("month", Transaction.date),
            Transaction.kind,
            Transaction.currency,
        )
    )

    totals: dict[str, dict[str, Decimal]] = {}
    missing: set[str] = set()
    for year, mon, kind, currency, total in rows:
        converted = convert(Decimal(total), currency, user.base_currency, rates)
        if converted is None:
            missing.add(currency)
            continue
        key = f"{int(year):04d}-{int(mon):02d}"
        bucket = totals.setdefault(key, {"income": Decimal("0"), "expense": Decimal("0")})
        bucket[kind] += converted

    series = []
    year, mon = start.year, start.month
    for _ in range(months):
        key = f"{year:04d}-{mon:02d}"
        bucket = totals.get(key, {})
        series.append(
            {
                "month": key,
                "income": bucket.get("income", Decimal("0")),
                "expense": bucket.get("expense", Decimal("0")),
            }
        )
        year, mon = (year + 1, 1) if mon == 12 else (year, mon + 1)

    return {"months": series, "currency": user.base_currency, "missing_rates": sorted(missing)}


def by_category(
    db: Session,
    user: User,
    date_from: date | None,
    date_to: date | None,
    kind: str,
) -> dict:
    rates, _ = get_rates(db)
    query = (
        select(Transaction.category_id, Transaction.currency, func.sum(Transaction.amount))
        .where(Transaction.user_id == user.id, Transaction.kind == kind)
        .group_by(Transaction.category_id, Transaction.currency)
    )
    if date_from is not None:
        query = query.where(Transaction.date >= date_from)
    if date_to is not None:
        query = query.where(Transaction.date <= date_to)

    names = dict(
        db.execute(select(Category.id, Category.name).where(Category.user_id == user.id)).all()
    )
    totals: dict[uuid.UUID | None, Decimal] = {}
    missing: set[str] = set()
    for category_id, currency, total in db.execute(query):
        converted = convert(Decimal(total), currency, user.base_currency, rates)
        if converted is None:
            missing.add(currency)
            continue
        totals[category_id] = totals.get(category_id, Decimal("0")) + converted

    items = [
        {"category_id": category_id, "name": names.get(category_id, UNCATEGORIZED), "total": total}
        for category_id, total in sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    ]
    return {"items": items, "currency": user.base_currency, "missing_rates": sorted(missing)}


def _money(value: Decimal, currency: str) -> str:
    # formato es-CO: punto de miles, coma decimal
    text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} {currency}"


def _latin1(text: str) -> str:
    # las fuentes core de fpdf2 son latin-1; se reemplaza lo que no quepa (emojis, etc.)
    return text.encode("latin-1", "replace").decode("latin-1")


def report_pdf(db: Session, user: User, month: str) -> bytes:
    start, end = _month_range(month)
    rates, _ = get_rates(db)
    base = user.base_currency

    income = expense = Decimal("0")
    missing: set[str] = set()
    rows = db.execute(
        select(Transaction.kind, Transaction.currency, func.sum(Transaction.amount))
        .where(
            Transaction.user_id == user.id,
            Transaction.kind != "transfer",
            Transaction.date >= start,
            Transaction.date < end,
        )
        .group_by(Transaction.kind, Transaction.currency)
    )
    for kind, currency, total in rows:
        converted = convert(Decimal(total), currency, base, rates)
        if converted is None:
            missing.add(currency)
        elif kind == "income":
            income += converted
        else:
            expense += converted

    categories = by_category(db, user, start, end - timedelta(days=1), "expense")
    account_names = dict(
        db.execute(select(Account.id, Account.name).where(Account.user_id == user.id)).all()
    )
    category_names = dict(
        db.execute(select(Category.id, Category.name).where(Category.user_id == user.id)).all()
    )
    transactions = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user.id, Transaction.date >= start, Transaction.date < end)
        .order_by(Transaction.date, Transaction.created_at)
    ).all()

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", "B", 16)
    pdf.cell(0, 10, _latin1(f"Finiova — Reporte {month}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 10)
    pdf.set_text_color(120)
    pdf.cell(0, 6, _latin1(f"{user.name} · moneda base {base}"), new_x="LMARGIN", new_y="NEXT")
    if missing:
        pdf.cell(
            0,
            6,
            _latin1(f"Sin tasa de cambio (excluido): {', '.join(sorted(missing))}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    pdf.set_text_color(0)
    pdf.ln(4)

    pdf.set_font("helvetica", "B", 12)
    pdf.cell(0, 8, "Resumen", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 11)
    for label, value in (
        ("Ingresos", income),
        ("Gastos", expense),
        ("Ahorro", income - expense),
    ):
        pdf.cell(40, 7, label)
        pdf.cell(60, 7, _latin1(_money(value, base)), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    if categories["items"]:
        pdf.set_font("helvetica", "B", 12)
        pdf.cell(0, 8, _latin1("Gastos por categoría"), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", "", 11)
        for item in categories["items"]:
            pdf.cell(90, 7, _latin1(item["name"]))
            pdf.cell(
                60,
                7,
                _latin1(_money(item["total"], base)),
                align="R",
                new_x="LMARGIN",
                new_y="NEXT",
            )
        pdf.ln(4)

    pdf.set_font("helvetica", "B", 12)
    pdf.cell(0, 8, _latin1(f"Transacciones ({len(transactions)})"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "B", 9)
    widths = (20, 24, 56, 40, 50)
    for width, header in zip(widths, ("Fecha", "Tipo", "Descripción", "Categoría", "Monto")):
        pdf.cell(width, 6, _latin1(header), border="B")
    pdf.ln()
    pdf.set_font("helvetica", "", 9)
    for tx in transactions:
        description = tx.description or account_names.get(tx.account_id, "")
        pdf.cell(widths[0], 6, tx.date.isoformat())
        pdf.cell(widths[1], 6, KIND_LABELS[tx.kind])
        pdf.cell(widths[2], 6, _latin1(description[:32]))
        pdf.cell(widths[3], 6, _latin1(category_names.get(tx.category_id, "")[:22]))
        sign = "-" if tx.kind == "expense" else "+" if tx.kind == "income" else ""
        pdf.cell(
            widths[4],
            6,
            _latin1(f"{sign}{_money(tx.amount, tx.currency)}"),
            align="R",
            new_x="LMARGIN",
            new_y="NEXT",
        )

    return bytes(pdf.output())
