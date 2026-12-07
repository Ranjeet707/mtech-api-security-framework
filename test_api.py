import time
import pytest
import requests
from jsonschema import validate

BASE_URL = "http://127.0.0.1:8000"
HEADERS = {"Authorization": "Bearer secret-mtech-token-2026"}

PRODUCT_LIST_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "name": {"type": "string"},
            "stock": {"type": "integer"},
            "price": {"type": "number"},
        },
        "required": ["id", "name", "stock", "price"],
    },
}


@pytest.fixture(autouse=True)
def reset_warehouse_teardown():
    """Ensures stock resets to 10 before and after each test run for isolation."""
    requests.post(f"{BASE_URL}/reset", headers=HEADERS)
    yield
    requests.post(f"{BASE_URL}/reset", headers=HEADERS)


def test_01_security_gate_unauthorized():
    """Verify server blocks access without a valid Bearer token (401)."""
    response = requests.get(f"{BASE_URL}/products")
    assert response.status_code == 401


def test_02_contract_and_latency_validation():
    """Verify response matches JSONSchema blueprint and responds under 2.0s."""
    start = time.time()
    response = requests.get(f"{BASE_URL}/products", headers=HEADERS)
    elapsed = time.time() - start

    assert response.status_code == 200
    assert elapsed < 2.0
    validate(instance=response.json(), schema=PRODUCT_LIST_SCHEMA)


def test_03_negative_flash_sale_over_order():
    """Verify server rejects ordering 50 units when only 10 are in stock (400)."""
    payload = {"product_id": 1, "quantity": 50}
    response = requests.post(f"{BASE_URL}/orders", json=payload, headers=HEADERS)
    assert response.status_code == 400
    assert "Insufficient stock" in response.json()["detail"]


def test_04_positive_order_and_stock_audit():
    """Verify valid order of 2 units succeeds (201) and reduces stock from 10 to 8."""
    payload = {"product_id": 1, "quantity": 2}
    order_res = requests.post(f"{BASE_URL}/orders", json=payload, headers=HEADERS)
    assert order_res.status_code == 201
    assert order_res.json()["remaining_stock"] == 8

    # Audit warehouse state directly
    audit_res = requests.get(f"{BASE_URL}/products", headers=HEADERS)
    assert audit_res.json()[0]["stock"] == 8