from decimal import Decimal


def make_account(client, headers, **over):
    body = {"name": "Banco", "type": "bank", "currency": "COP", "initial_balance": "1000000.00"}
    body.update(over)
    return client.post("/api/v1/accounts", json=body, headers=headers).json()


def test_networth_multicurrency_with_debts(client, auth):
    headers = auth()
    make_account(client, headers)  # +1.000.000 COP
    make_account(
        client,
        headers,
        name="Visa",
        type="credit_card",
        initial_balance="-200000.00",
        credit_limit="5000000.00",
    )
    make_account(client, headers, name="USD", currency="USD", initial_balance="100.00")
    client.post(
        "/api/v1/loans",
        json={"name": "Crédito", "kind": "borrowed", "principal": "300000.00", "currency": "COP"},
        headers=headers,
    )
    client.post(
        "/api/v1/loans",
        json={"name": "Juan me debe", "kind": "lent", "principal": "50.00", "currency": "USD"},
        headers=headers,
    )

    networth = client.get("/api/v1/accounts/networth", headers=headers).json()
    by_currency = {n["currency"]: n for n in networth}
    cop, usd = by_currency["COP"], by_currency["USD"]
    assert Decimal(str(cop["assets"])) == Decimal("1000000.00")
    assert Decimal(str(cop["debts"])) == Decimal("500000.00")  # tarjeta 200k + préstamo 300k
    assert Decimal(str(cop["net"])) == Decimal("500000.00")
    assert Decimal(str(usd["assets"])) == Decimal("150.00")  # cuenta 100 + me deben 50
    assert Decimal(str(usd["net"])) == Decimal("150.00")


def test_adjust_up_creates_income_with_category(client, auth):
    headers = auth()
    account = make_account(client, headers, name="CDT", type="investment")
    res = client.post(
        f"/api/v1/accounts/{account['id']}/adjust",
        json={"new_balance": "1050000.00"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    tx = res.json()
    assert tx["kind"] == "income"
    assert Decimal(str(tx["amount"])) == Decimal("50000.00")
    categories = client.get("/api/v1/categories", headers=headers).json()
    category = next(c for c in categories if c["id"] == tx["category_id"])
    assert category["name"] == "Rendimientos"

    balance = client.get(f"/api/v1/accounts/{account['id']}", headers=headers).json()["balance"]
    assert Decimal(str(balance)) == Decimal("1050000.00")


def test_adjust_down_and_noop(client, auth):
    headers = auth()
    account = make_account(client, headers, name="Fondo", type="investment")
    res = client.post(
        f"/api/v1/accounts/{account['id']}/adjust",
        json={"new_balance": "900000.00"},
        headers=headers,
    )
    assert res.json()["kind"] == "expense"
    # mismo valor otra vez → 400
    res = client.post(
        f"/api/v1/accounts/{account['id']}/adjust",
        json={"new_balance": "900000.00"},
        headers=headers,
    )
    assert res.status_code == 400


def test_credit_limit_roundtrip(client, auth):
    headers = auth()
    card = make_account(
        client,
        headers,
        name="Visa",
        type="credit_card",
        initial_balance="0",
        credit_limit="3000000.00",
    )
    assert Decimal(str(card["credit_limit"])) == Decimal("3000000.00")
    res = client.patch(
        f"/api/v1/accounts/{card['id']}", json={"credit_limit": "4000000.00"}, headers=headers
    )
    assert Decimal(str(res.json()["credit_limit"])) == Decimal("4000000.00")
