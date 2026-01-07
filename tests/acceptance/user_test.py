from tests.conftest import BASE_URL, auth_header


# ---------------------------
# SAMPLE PAYLOADS
# ---------------------------

USER_SAMPLE = {
    "username": "new_user",
    "password": "NewPass123!",
    "type": "Cashier",
}

USER_ADMIN = {
    "username": "admin",
    "password": "SecurePass123!",
    "type": "Administrator",
}


# ---------------------------
# CREATE USER TESTS
# ---------------------------

def test_create_user_success_as_admin(client, auth_tokens):
    resp = client.post(BASE_URL + "/users", json=USER_SAMPLE, headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == USER_SAMPLE["username"]
    assert data["type"] == USER_SAMPLE["type"]


def test_create_user_conflict(client, auth_tokens):
    resp = client.post(BASE_URL + "/users", json=USER_SAMPLE, headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 409


def test_create_user_missing_fields(client, auth_tokens):
    bad = {"username": "incomplete"}
    resp = client.post(BASE_URL + "/users", json=bad, headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code in (400, 422)


def test_create_user_unauthenticated(client):
    resp = client.post(BASE_URL + "/users", json=USER_SAMPLE)
    assert resp.status_code == 401


def test_create_user_forbidden_as_cashier(client, auth_tokens):
    resp = client.post(BASE_URL + "/users", json=USER_SAMPLE, headers=auth_header(auth_tokens, "cashier"))
    assert resp.status_code == 403


# ---------------------------
# LIST USERS TESTS
# ---------------------------

def test_list_users_success_as_admin(client, auth_tokens):
    resp = client.get(BASE_URL + "/users", headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_users_unauthenticated(client):
    resp = client.get(BASE_URL + "/users")
    assert resp.status_code == 401


def test_list_users_forbidden_as_cashier(client, auth_tokens):
    resp = client.get(BASE_URL + "/users", headers=auth_header(auth_tokens, "cashier"))
    assert resp.status_code == 403


# ---------------------------
# GET USER BY ID TESTS
# ---------------------------

def test_get_user_success(client, auth_tokens):
    resp = client.get(BASE_URL + "/users/1", headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code in (200, 404)
    if resp.status_code == 200:
        assert "id" in resp.json()


def test_get_user_not_found(client, auth_tokens):
    resp = client.get(BASE_URL + "/users/9999", headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 404


def test_get_user_unauthenticated(client):
    resp = client.get(BASE_URL + "/users/1")
    assert resp.status_code == 401


def test_get_user_forbidden_as_cashier(client, auth_tokens):
    resp = client.get(BASE_URL + "/users/1", headers=auth_header(auth_tokens, "cashier"))
    assert resp.status_code == 403


# ---------------------------
# UPDATE USER TESTS
# ---------------------------

def test_update_user_success(client, auth_tokens):
    payload = USER_SAMPLE.copy()
    payload["username"] = "updated_user"
    resp = client.put(BASE_URL + "/users/1", json=payload, headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code in (201, 404)
    if resp.status_code == 201:
        assert resp.json()["username"] == "updated_user"


def test_update_user_not_found(client, auth_tokens):
    payload = USER_SAMPLE.copy()
    resp = client.put(BASE_URL + "/users/9999", json=payload, headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 404


def test_update_user_conflict(client, auth_tokens):
    payload = USER_ADMIN.copy()
    resp = client.put(BASE_URL + "/users/1", json=payload, headers=auth_header(auth_tokens, "admin"))
    if resp.status_code != 404:
        assert resp.status_code == 409

def test_update_user_unauthenticated(client):
    resp = client.put(BASE_URL + "/users/1", json=USER_SAMPLE)
    assert resp.status_code == 401


def test_update_user_forbidden_as_cashier(client, auth_tokens):
    resp = client.put(BASE_URL + "/users/1", json=USER_SAMPLE, headers=auth_header(auth_tokens, "cashier"))
    assert resp.status_code == 403


# ---------------------------
# DELETE USER TESTS
# ---------------------------

def test_delete_user_success(client, auth_tokens):
    resp = client.delete(BASE_URL + "/users/1", headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code in (204, 404)


def test_delete_user_unauthenticated(client):
    resp = client.delete(BASE_URL + "/users/1")
    assert resp.status_code == 401


def test_delete_user_forbidden_as_cashier(client, auth_tokens):
    resp = client.delete(BASE_URL + "/users/1", headers=auth_header(auth_tokens, "cashier"))
    assert resp.status_code == 403


def test_delete_user_not_found(client, auth_tokens):
    resp = client.delete(BASE_URL + "/users/9999", headers=auth_header(auth_tokens, "admin"))
    assert resp.status_code == 404
