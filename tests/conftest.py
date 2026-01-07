import asyncio
import os
from fastapi.testclient import TestClient

os.environ["TESTING"] = "1"  # testing run
print(">>> Setting test DB environment:")

from main import app
from init_db import reset, init_test_db
import pytest

client = TestClient(app)
BASE_URL = "http://127.0.0.1:8000/api/v1"

@pytest.fixture(scope="session", autouse=True)
def init_test_database():
    """Reset and initialize the test database once per session."""
    loop = asyncio.new_event_loop()
    loop.run_until_complete(reset())
    loop.run_until_complete(init_test_db())

@pytest.fixture(scope="session", autouse=True)
def auth_tokens(init_test_database):
    """Authenticate users and provide JWT tokens."""

    users = {
        "admin": {"username": "admin", "password": "admin123!@#"},
        "manager": {"username": "ShopManager", "password": "ShManager"},
        "cashier": {"username": "Cashier", "password": "Cashier"},
    }

    tokens = {}
    for role, creds in users.items():
        response = client.post(BASE_URL + "/auth", json=creds)
        assert response.status_code == 200, f"Login failed for {role}"
        tokens[role] = f"Bearer {response.json()['token']}"

    return tokens

@pytest.fixture(scope="module")
def charged_balance(auth_tokens):
    """Set an init balance before running tests in module scope."""

    response = client.post(
        BASE_URL + "/balance/set?amount=100000",
        headers={"Authorization": auth_tokens["admin"]}
    )
    assert response.status_code == 201, "Failed to set initial balance"

def auth_header(tokens, role: str):
    return {"Authorization": tokens[role]}