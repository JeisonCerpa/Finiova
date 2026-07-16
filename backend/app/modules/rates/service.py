import json
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.rates.models import ExchangeRate

RATES_URL = "https://open.er-api.com/v6/latest/USD"
TTL = timedelta(hours=24)


def _fetch_rates() -> dict[str, Decimal]:
    """Descarga las tasas USD→moneda; los tests hacen monkeypatch de esta función."""
    with urllib.request.urlopen(RATES_URL, timeout=5) as res:
        data = json.load(res)
    return {code: Decimal(str(rate)) for code, rate in data["rates"].items()}


def get_rates(db: Session) -> tuple[dict[str, Decimal], datetime | None]:
    """Tasas cacheadas en DB; refresca de la API si tienen más de 24h."""
    rows = db.scalars(select(ExchangeRate)).all()
    fetched_at = rows[0].fetched_at if rows else None
    if fetched_at is not None and fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=timezone.utc)  # SQLite devuelve naive
    now = datetime.now(timezone.utc)

    if fetched_at is None or now - fetched_at > TTL:
        try:
            fresh = _fetch_rates()
        except Exception:  # sin red o API caída: mejor tasas viejas que nada
            fresh = None
        if fresh:
            existing = {row.currency: row for row in rows}
            for code, rate in fresh.items():
                if code in existing:
                    existing[code].rate_usd = rate
                    existing[code].fetched_at = now
                else:
                    db.add(ExchangeRate(currency=code, rate_usd=rate, fetched_at=now))
            db.commit()
            return fresh, now

    return {row.currency: row.rate_usd for row in rows}, fetched_at


def convert(
    amount: Decimal, from_currency: str, to_currency: str, rates: dict[str, Decimal]
) -> Decimal | None:
    """None si falta alguna tasa: nunca se inventa una conversión 1:1."""
    if from_currency == to_currency:
        return amount
    if from_currency not in rates or to_currency not in rates:
        return None
    return (amount / rates[from_currency] * rates[to_currency]).quantize(Decimal("0.01"))
