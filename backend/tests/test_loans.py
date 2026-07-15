from decimal import Decimal


def make_account(client, headers, **over):
    body = {"name": "Banco", "type": "bank", "currency": "COP", "initial_balance": "1000000.00"}
    body.update(over)
    return client.post("/api/v1/accounts", json=body, headers=headers).json()


def make_loan(client, headers, **over):
    body = {
        "name": "Crédito banco",
        "kind": "borrowed",
        "principal": "1000000.00",
        "currency": "COP",
    }
    body.update(over)
    res = client.post("/api/v1/loans", json=body, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def balance_of(client, headers, account_id) -> Decimal:
    res = client.get(f"/api/v1/accounts/{account_id}", headers=headers)
    return Decimal(str(res.json()["balance"]))


def test_payment_reduces_capital_only(client, auth):
    headers = auth()
    account = make_account(client, headers)
    loan = make_loan(client, headers)

    res = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={
            "account_id": account["id"],
            "amount": "100000.00",
            "interest_amount": "20000.00",
            "date": "2026-07-15",
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    assert res.json()["kind"] == "expense"

    loan = client.get(f"/api/v1/loans/{loan['id']}", headers=headers).json()
    assert Decimal(str(loan["pending"])) == Decimal("920000.00")  # solo baja el capital
    assert Decimal(str(loan["paid_capital"])) == Decimal("80000.00")
    # pero de la cuenta sale el pago completo
    assert balance_of(client, headers, account["id"]) == Decimal("900000.00")


def test_lent_loan_payment_is_income(client, auth):
    headers = auth()
    account = make_account(client, headers, initial_balance="0")
    loan = make_loan(client, headers, name="Le presté a Juan", kind="lent", principal="500000.00")

    res = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={"account_id": account["id"], "amount": "200000.00", "date": "2026-07-15"},
        headers=headers,
    )
    assert res.json()["kind"] == "income"
    assert balance_of(client, headers, account["id"]) == Decimal("200000.00")
    loan = client.get(f"/api/v1/loans/{loan['id']}", headers=headers).json()
    assert Decimal(str(loan["pending"])) == Decimal("300000.00")


def test_delete_payment_restores_debt(client, auth):
    headers = auth()
    account = make_account(client, headers)
    loan = make_loan(client, headers)
    payment = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={"account_id": account["id"], "amount": "100000.00", "date": "2026-07-15"},
        headers=headers,
    ).json()

    assert (
        client.delete(f"/api/v1/transactions/{payment['id']}", headers=headers).status_code == 204
    )
    loan = client.get(f"/api/v1/loans/{loan['id']}", headers=headers).json()
    assert Decimal(str(loan["pending"])) == Decimal("1000000.00")


def test_loan_validations(client, auth):
    headers = auth()
    account = make_account(client, headers)
    usd = make_account(client, headers, name="USD", currency="USD")
    loan = make_loan(client, headers)

    # interés >= pago
    res = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={
            "account_id": account["id"],
            "amount": "100.00",
            "interest_amount": "100.00",
            "date": "2026-07-15",
        },
        headers=headers,
    )
    assert res.status_code == 400
    # moneda distinta a la del préstamo
    res = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={"account_id": usd["id"], "amount": "100.00", "date": "2026-07-15"},
        headers=headers,
    )
    assert res.status_code == 400
    # préstamo cerrado no acepta pagos
    client.patch(f"/api/v1/loans/{loan['id']}", json={"is_closed": True}, headers=headers)
    res = client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={"account_id": account["id"], "amount": "100.00", "date": "2026-07-15"},
        headers=headers,
    )
    assert res.status_code == 400


def test_delete_loan_with_payments_conflict(client, auth):
    headers = auth()
    account = make_account(client, headers)
    loan = make_loan(client, headers)
    client.post(
        f"/api/v1/loans/{loan['id']}/payments",
        json={"account_id": account["id"], "amount": "100.00", "date": "2026-07-15"},
        headers=headers,
    )
    assert client.delete(f"/api/v1/loans/{loan['id']}", headers=headers).status_code == 409

    empty = make_loan(client, headers, name="Sin pagos")
    assert client.delete(f"/api/v1/loans/{empty['id']}", headers=headers).status_code == 204


def test_loan_isolation(client, auth):
    headers = auth()
    intruder = auth("otro@example.com")
    loan = make_loan(client, headers)
    assert client.get(f"/api/v1/loans/{loan['id']}", headers=intruder).status_code == 404
    assert client.get("/api/v1/loans", headers=intruder).json() == []
