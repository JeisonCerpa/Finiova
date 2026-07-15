import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

TRANSACTION_KINDS = ("income", "expense", "transfer")


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_amount_positive"),
        # transfer ⇔ tiene cuenta destino y no tiene categoría
        CheckConstraint(
            "(kind = 'transfer' AND transfer_account_id IS NOT NULL AND category_id IS NULL)"
            " OR (kind <> 'transfer' AND transfer_account_id IS NULL AND transfer_amount IS NULL)",
            name="ck_transfer_fields",
        ),
        # el interés solo existe en pagos de préstamo y es parte del monto
        CheckConstraint(
            "interest_amount IS NULL OR (loan_id IS NOT NULL AND interest_amount < amount)",
            name="ck_interest_on_loans",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    account_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("accounts.id"), index=True)
    kind: Mapped[str] = mapped_column(
        Enum(*TRANSACTION_KINDS, name="transaction_kind", native_enum=False, create_constraint=True)
    )
    # siempre positivo; el signo lo da kind
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3))
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("categories.id"), nullable=True
    )
    transfer_account_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("accounts.id"), nullable=True
    )
    # monto recibido si la cuenta destino tiene otra moneda; null = mismo monto
    transfer_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    # pago de préstamo: la transacción queda ligada y solo (amount - interest_amount) baja la deuda
    loan_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("loans.id"), nullable=True, index=True
    )
    interest_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
