from decimal import Decimal


def make_account(client, headers, **over):
    body = {"name": "Ahorros viaje", "type": "savings", "currency": "COP", "initial_balance": "0"}
    body.update(over)
    return client.post("/api/v1/accounts", json=body, headers=headers).json()


def test_goal_progress_is_account_balance(client, auth):
    headers = auth()
    account = make_account(client, headers, initial_balance="300000.00")
    res = client.post(
        "/api/v1/goals",
        json={"name": "Viaje", "account_id": account["id"], "target_amount": "1000000.00"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    goal = res.json()
    assert Decimal(str(goal["current_amount"])) == Decimal("300000.00")
    assert goal["currency"] == "COP"

    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account["id"],
            "kind": "income",
            "amount": "200000.00",
            "date": "2026-07-15",
        },
        headers=headers,
    )
    goals = client.get("/api/v1/goals", headers=headers).json()
    assert Decimal(str(goals[0]["current_amount"])) == Decimal("500000.00")


def test_goal_foreign_account_404(client, auth):
    headers = auth()
    intruder = auth("otro@example.com")
    account = make_account(client, headers)
    res = client.post(
        "/api/v1/goals",
        json={"name": "Meta ajena", "account_id": account["id"], "target_amount": "100.00"},
        headers=intruder,
    )
    assert res.status_code == 404


def test_budget_spent_includes_subcategories(client, auth):
    headers = auth()
    account = make_account(client, headers, name="Banco", type="bank", initial_balance="1000000")
    parent = client.post(
        "/api/v1/categories", json={"name": "Comida", "kind": "expense"}, headers=headers
    ).json()
    child = client.post(
        "/api/v1/categories",
        json={"name": "Restaurantes", "kind": "expense", "parent_id": parent["id"]},
        headers=headers,
    ).json()

    budget = client.post(
        "/api/v1/budgets",
        json={"category_id": parent["id"], "amount": "500000.00"},
        headers=headers,
    ).json()

    for category_id, amount, day in (
        (parent["id"], "100000.00", "05"),
        (child["id"], "50000.00", "10"),
    ):
        client.post(
            "/api/v1/transactions",
            json={
                "account_id": account["id"],
                "kind": "expense",
                "amount": amount,
                "category_id": category_id,
                "date": f"2026-07-{day}",
            },
            headers=headers,
        )
    # gasto de otro mes: no debe contar
    client.post(
        "/api/v1/transactions",
        json={
            "account_id": account["id"],
            "kind": "expense",
            "amount": "999.00",
            "category_id": parent["id"],
            "date": "2026-06-15",
        },
        headers=headers,
    )

    budgets = client.get("/api/v1/budgets?month=2026-07", headers=headers).json()
    assert Decimal(str(budgets[0]["spent"])) == Decimal("150000.00")

    # duplicado 409, categoría income 400
    res = client.post(
        "/api/v1/budgets", json={"category_id": parent["id"], "amount": "1.00"}, headers=headers
    )
    assert res.status_code == 409
    income = next(
        c for c in client.get("/api/v1/categories", headers=headers).json() if c["kind"] == "income"
    )
    res = client.post(
        "/api/v1/budgets", json={"category_id": income["id"], "amount": "1.00"}, headers=headers
    )
    assert res.status_code == 400

    # patch y delete
    res = client.patch(
        f"/api/v1/budgets/{budget['id']}", json={"amount": "600000.00"}, headers=headers
    )
    assert res.status_code == 200
    assert client.delete(f"/api/v1/budgets/{budget['id']}", headers=headers).status_code == 204
