REGISTER = {"email": "Ana@Test.com", "password": "secreta123", "name": "Ana"}


def _register(client, **overrides):
    return client.post("/api/v1/auth/register", json={**REGISTER, **overrides})


def test_register_devuelve_tokens(client):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["access_token"] and body["refresh_token"]


def test_register_email_duplicado(client):
    _register(client)
    r = _register(client, email="ana@test.com")  # el email se normaliza a minúsculas
    assert r.status_code == 409


def test_login_y_me(client):
    _register(client)
    r = client.post("/api/v1/auth/login", json={"email": "ana@test.com", "password": "secreta123"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "ana@test.com"
    assert me.json()["base_currency"] == "COP"


def test_login_password_incorrecta(client):
    _register(client)
    r = client.post("/api/v1/auth/login", json={"email": "ana@test.com", "password": "mala1234"})
    assert r.status_code == 401


def test_me_sin_token(client):
    assert client.get("/api/v1/users/me").status_code == 401


def test_refresh(client):
    tokens = _register(client).json()
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200
    assert r.json()["access_token"]


def test_refresh_con_access_token_falla(client):
    tokens = _register(client).json()
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert r.status_code == 401
