from decimal import Decimal


def make_account(client, headers, **over):
    body = {"name": "Banco", "type": "bank", "currency": "COP", "initial_balance": "1000.00"}
    body.update(over)
    return client.post("/api/v1/accounts", json=body, headers=headers).json()


def balance_of(client, headers, account_id) -> Decimal:
    res = client.get(f"/api/v1/accounts/{account_id}", headers=headers)
    return Decimal(str(res.json()["balance"]))


def test_income_and_expense_move_balance(client, auth):
    headers = auth()
    account = make_account(client, headers)

    for kind, amount in (("income", "500.00"), ("expense", "200.00")):
        res = client.post(
            "/api/v1/transactions",
            json={
                "account_id": account["id"],
                "kind": kind,
                "amount": amount,
                "date": "2026-07-15",
            },
            headers=headers,
        )
        assert res.status_code == 201, res.text
        assert res.json()["currency"] == "COP"

    assert balance_of(client, headers, account["id"]) == Decimal("1300.00")


def test_transfer_same_currency(client, auth):
    headers = auth()
    origin = make_account(client, headers, name="Origen")
    destination = make_account(client, headers, name="Destino", initial_balance="0")

    res = client.post(
        "/api/v1/transactions",
        json={
            "account_id": origin["id"],
            "kind": "transfer",
            "amount": "300.00",
            "transfer_account_id": destination["id"],
            "date": "2026-07-15",
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    assert balance_of(client, headers, origin["id"]) == Decimal("700.00")
    assert balance_of(client, headers, destination["id"]) == Decimal("300.00")


def test_transfer_cross_currency_requires_amount(client, auth):
    headers = auth()
    origin = make_account(client, headers, name="COP")
    destination = make_account(client, headers, name="USD", currency="USD", initial_balance="0")

    body = {
        "account_id": origin["id"],
        "kind": "transfer",
        "amount": "400000.00",
        "transfer_account_id": destination["id"],
        "date": "2026-07-15",
    }
    assert client.post("/api/v1/transactions", json=body, headers=headers).status_code == 400

    body["transfer_amount"] = "100.00"
    assert client.post("/api/v1/transactions", json=body, headers=headers).status_code == 201
    assert balance_of(client, headers, destination["id"]) == Decimal("100.00")


def test_transfer_validation_rules(client, auth):
    headers = auth()
    account = make_account(client, headers)
    categories = client.get("/api/v1/categories", headers=headers).json()
    expense = next(c for c in categories if c["kind"] == "expense")

    base = {"account_id": account["id"], "amount": "10.00", "date": "2026-07-15"}
    cases = [
        {"kind": "transfer"},  # sin destino
        {"kind": "transfer", "transfer_account_id": account["id"]},  # destino = origen
        {"kind": "expense", "transfer_account_id": account["id"]},  # destino sin ser transfer
        {"kind": "income", "category_id": expense["id"]},  # categoría de otro tipo
    ]
    for extra in cases:
        res = client.post("/api/v1/transactions", json=base | extra, headers=headers)
        assert res.status_code == 400, extra


def test_filters_and_pagination(client, auth):
    headers = auth()
    account = make_account(client, headers)
    other = make_account(client, headers, name="Otra", initial_balance="0")

    for i in range(3):
        client.post(
            "/api/v1/transactions",
            json={
                "account_id": account["id"],
                "kind": "expense",
                "amount": "10.00",
                "date": f"2026-07-0{i + 1}",
            },
            headers=headers,
        )
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account["id"],
            "kind": "transfer",
            "amount": "50.00",
            "transfer_account_id": other["id"],
            "date": "2026-07-10",
        },
        headers=headers,
    )

    res = client.get("/api/v1/transactions?kind=expense", headers=headers).json()
    assert res["total"] == 3

    # la cuenta destino ve la transferencia entrante como movimiento suyo
    res = client.get(f"/api/v1/transactions?account_id={other['id']}", headers=headers).json()
    assert res["total"] == 1
    assert res["items"][0]["kind"] == "transfer"

    res = client.get("/api/v1/transactions?from=2026-07-02&to=2026-07-03", headers=headers).json()
    assert res["total"] == 2

    res = client.get("/api/v1/transactions?page=2&size=3", headers=headers).json()
    assert res["total"] == 4
    assert len(res["items"]) == 1


def test_patch_and_isolation(client, auth):
    headers = auth()
    intruder = auth("otro@example.com")
    account = make_account(client, headers)
    tx = client.post(
        "/api/v1/transactions",
        json={
            "account_id": account["id"],
            "kind": "expense",
            "amount": "10.00",
            "date": "2026-07-15",
        },
        headers=headers,
    ).json()

    res = client.patch(
        f"/api/v1/transactions/{tx['id']}",
        json={"amount": "25.00", "description": "Almuerzo"},
        headers=headers,
    )
    assert res.status_code == 200
    assert Decimal(str(res.json()["amount"])) == Decimal("25.00")

    assert client.get(f"/api/v1/transactions/{tx['id']}", headers=intruder).status_code == 404
    assert client.delete(f"/api/v1/transactions/{tx['id']}", headers=intruder).status_code == 404
