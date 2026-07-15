def test_register_seeds_defaults(client, auth):
    headers = auth()
    categories = client.get("/api/v1/categories", headers=headers).json()
    kinds = {c["kind"] for c in categories}
    assert kinds == {"income", "expense"}
    assert len(categories) >= 8


def test_create_subcategory_same_kind_only(client, auth):
    headers = auth()
    categories = client.get("/api/v1/categories", headers=headers).json()
    expense = next(c for c in categories if c["kind"] == "expense")
    income = next(c for c in categories if c["kind"] == "income")

    res = client.post(
        "/api/v1/categories",
        json={"name": "Restaurantes", "kind": "expense", "parent_id": expense["id"]},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["parent_id"] == expense["id"]

    res = client.post(
        "/api/v1/categories",
        json={"name": "Inválida", "kind": "expense", "parent_id": income["id"]},
        headers=headers,
    )
    assert res.status_code == 400


def test_delete_rules(client, auth):
    headers = auth()
    category = client.post(
        "/api/v1/categories", json={"name": "Mascotas", "kind": "expense"}, headers=headers
    ).json()

    account = client.post(
        "/api/v1/accounts",
        json={"name": "Banco", "type": "bank", "currency": "COP"},
        headers=headers,
    ).json()
    tx = {
        "account_id": account["id"],
        "kind": "expense",
        "amount": "10.00",
        "category_id": category["id"],
        "date": "2026-07-15",
    }
    tx_id = client.post("/api/v1/transactions", json=tx, headers=headers).json()["id"]

    assert client.delete(f"/api/v1/categories/{category['id']}", headers=headers).status_code == 409

    client.delete(f"/api/v1/transactions/{tx_id}", headers=headers)
    assert client.delete(f"/api/v1/categories/{category['id']}", headers=headers).status_code == 204
