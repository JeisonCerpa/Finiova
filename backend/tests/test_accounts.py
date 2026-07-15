from decimal import Decimal


def make_account(client, headers, **over):
    body = {"name": "Banco", "type": "bank", "currency": "COP", "initial_balance": "1000.00"}
    body.update(over)
    res = client.post("/api/v1/accounts", json=body, headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def test_create_and_list(client, auth):
    headers = auth()
    account = make_account(client, headers)
    assert Decimal(str(account["balance"])) == Decimal("1000.00")

    res = client.get("/api/v1/accounts", headers=headers)
    assert [a["id"] for a in res.json()] == [account["id"]]


def test_patch_and_archive(client, auth):
    headers = auth()
    account = make_account(client, headers)
    res = client.patch(
        f"/api/v1/accounts/{account['id']}",
        json={"name": "Efectivo", "is_archived": True},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["name"] == "Efectivo"
    assert res.json()["is_archived"] is True


def test_delete_empty_ok_but_with_transactions_conflict(client, auth):
    headers = auth()
    account = make_account(client, headers)
    tx = {
        "account_id": account["id"],
        "kind": "expense",
        "amount": "50.00",
        "date": "2026-07-15",
    }
    assert client.post("/api/v1/transactions", json=tx, headers=headers).status_code == 201

    res = client.delete(f"/api/v1/accounts/{account['id']}", headers=headers)
    assert res.status_code == 409

    empty = make_account(client, headers, name="Temporal")
    res = client.delete(f"/api/v1/accounts/{empty['id']}", headers=headers)
    assert res.status_code == 204


def test_user_isolation(client, auth):
    headers_a = auth("a@example.com")
    headers_b = auth("b@example.com")
    account = make_account(client, headers_a)

    assert client.get("/api/v1/accounts", headers=headers_b).json() == []
    res = client.get(f"/api/v1/accounts/{account['id']}", headers=headers_b)
    assert res.status_code == 404
