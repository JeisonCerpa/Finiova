from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.modules.rates import service as rates_service


@pytest.fixture()
def rates(monkeypatch):
    """Siembra tasas fijas sin tocar la red (monkeypatch de la API)."""

    def _set(mapping):
        monkeypatch.setattr(
            rates_service,
            "_fetch_rates",
            lambda: {code: Decimal(str(rate)) for code, rate in mapping.items()},
        )

    return _set


def _account(client, headers, name="Banco", currency="COP"):
    res = client.post(
        "/api/v1/accounts",
        json={"name": name, "type": "bank", "currency": currency, "initial_balance": "0"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def _tx(client, headers, account_id, kind, amount, tx_date, category_id=None):
    res = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account_id,
            "kind": kind,
            "amount": amount,
            "date": tx_date,
            "category_id": category_id,
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_rates_cached(client, auth, monkeypatch):
    calls = []

    def fake_fetch():
        calls.append(1)
        return {"USD": Decimal("1"), "COP": Decimal("4000")}

    monkeypatch.setattr(rates_service, "_fetch_rates", fake_fetch)
    headers = auth()
    res = client.get("/api/v1/rates", headers=headers)
    assert res.status_code == 200
    assert res.json()["base"] == "COP"
    assert Decimal(res.json()["rates"]["COP"]) == Decimal("4000")

    client.get("/api/v1/rates", headers=headers)  # segunda: cache, no refetch
    assert len(calls) == 1


def test_rates_fallback_to_stale(client, auth, monkeypatch, rates):
    rates({"USD": 1, "COP": 4000})
    headers = auth()
    client.get("/api/v1/rates", headers=headers)  # siembra el caché

    monkeypatch.setattr(rates_service, "TTL", timedelta(0))  # fuerza expiración

    def boom():
        raise OSError("sin red")

    monkeypatch.setattr(rates_service, "_fetch_rates", boom)
    res = client.get("/api/v1/rates", headers=headers)
    assert res.status_code == 200
    assert Decimal(res.json()["rates"]["COP"]) == Decimal("4000")


def test_monthly_converts_and_excludes_transfers(client, auth, rates):
    rates({"USD": 1, "COP": 4000})
    headers = auth()
    cop = _account(client, headers, "Banco", "COP")
    cop2 = _account(client, headers, "Ahorros", "COP")
    usd = _account(client, headers, "Gringa", "USD")
    today = date.today().isoformat()

    _tx(client, headers, cop, "income", "1000000", today)
    _tx(client, headers, usd, "expense", "100", today)  # 400.000 COP
    res = client.post(
        "/api/v1/transactions",
        json={
            "account_id": cop,
            "kind": "transfer",
            "amount": "50000",
            "transfer_account_id": cop2,
            "date": today,
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text

    res = client.get("/api/v1/analytics/monthly?months=3", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["currency"] == "COP"
    assert data["missing_rates"] == []
    assert len(data["months"]) == 3
    current = data["months"][-1]
    assert current["month"] == date.today().strftime("%Y-%m")
    assert Decimal(current["income"]) == Decimal("1000000")
    assert Decimal(current["expense"]) == Decimal("400000")
    # meses sin movimientos vienen en cero
    assert Decimal(data["months"][0]["income"]) == 0


def test_monthly_missing_rate_excluded(client, auth, rates):
    rates({"USD": 1, "COP": 4000})  # sin EUR
    headers = auth()
    eur = _account(client, headers, "Europea", "EUR")
    _tx(client, headers, eur, "expense", "100", date.today().isoformat())

    data = client.get("/api/v1/analytics/monthly?months=1", headers=headers).json()
    assert data["missing_rates"] == ["EUR"]
    assert Decimal(data["months"][0]["expense"]) == 0


def test_by_category(client, auth, rates):
    rates({"USD": 1, "COP": 4000})
    headers = auth()
    cop = _account(client, headers)
    categories = client.get("/api/v1/categories", headers=headers).json()
    expense_ids = [c["id"] for c in categories if c["kind"] == "expense"]
    today = date.today().isoformat()

    _tx(client, headers, cop, "expense", "30000", today, expense_ids[0])
    _tx(client, headers, cop, "expense", "70000", today, expense_ids[1])
    _tx(client, headers, cop, "expense", "10000", today)  # sin categoría
    _tx(client, headers, cop, "income", "500000", today)  # otro kind: fuera

    data = client.get("/api/v1/analytics/by-category?kind=expense", headers=headers).json()
    totals = [Decimal(item["total"]) for item in data["items"]]
    assert totals == sorted(totals, reverse=True)
    assert totals[0] == Decimal("70000")
    names = [item["name"] for item in data["items"]]
    assert "Sin categoría" in names
    assert len(data["items"]) == 3


def test_export_csv(client, auth):
    headers = auth()
    cop = _account(client, headers)
    _tx(client, headers, cop, "expense", "12345.67", "2026-07-01")
    _tx(client, headers, cop, "income", "99999", "2026-06-01")

    res = client.get("/api/v1/transactions/export?from=2026-07-01", headers=headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/csv")
    body = res.content.decode("utf-8-sig")
    assert body.splitlines()[0] == "Fecha,Tipo,Monto,Moneda,Categoría,Cuenta,Descripción"
    assert "12345.67" in body
    assert "99999" not in body  # filtrada por fecha


def test_report_pdf(client, auth, rates):
    rates({"USD": 1, "COP": 4000})
    headers = auth()
    cop = _account(client, headers)
    month = date.today().strftime("%Y-%m")
    _tx(client, headers, cop, "expense", "50000", date.today().isoformat())

    res = client.get(f"/api/v1/analytics/report?month={month}", headers=headers)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")
