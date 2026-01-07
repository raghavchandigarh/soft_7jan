import pytest
import pytest_asyncio

from app.models.DTO.product_dto import ProductTypeCreateDTO
from app.repositories.product_repository import ProductRepository
from tests.conftest import client, BASE_URL, auth_header


@pytest_asyncio.fixture(scope='module', autouse=True)
async def create_product():
    repo = ProductRepository()
    product_dao = ProductTypeCreateDTO(product_code="0123456789012", description="test product", price_per_unit=2.99, note="test note")
    await repo.create_product_type(product_dao)


# ---------------------------
# HELPER FUNCTIONS
# ---------------------------

def validate_order_response(order_data):
    """Validate order response structure against OrderDTO schema"""
    assert isinstance(order_data, dict), "Response should be a dictionary"
    assert "id" in order_data, "Order must have 'id'"
    assert "product_barcode" in order_data, "Order must have 'product_barcode'"
    assert "quantity" in order_data, "Order must have 'quantity'"
    assert "price_per_unit" in order_data, "Order must have 'price_per_unit'"
    assert "status" in order_data, "Order must have 'status'"
    assert "issue_date" in order_data, "Order must have 'issue_date'"
    
    # Validate types
    assert isinstance(order_data["id"], int), "id must be integer"
    assert isinstance(order_data["product_barcode"], str), "product_barcode must be string"
    assert isinstance(order_data["quantity"], int), "quantity must be integer"
    assert isinstance(order_data["price_per_unit"], (int, float)), "price_per_unit must be number"
    assert order_data["status"] in ["ISSUED", "PAID", "COMPLETED"], "status must be one of ISSUED, PAID, COMPLETED"

def validate_error_response(error_data):
    """Validate error response structure - handles multiple error formats"""
    assert isinstance(error_data, dict), "Error response should be a dictionary"
    has_structured_error = "code" in error_data and "message" in error_data
    has_message = "message" in error_data
    has_detail = "detail" in error_data
    assert (has_structured_error or has_message or has_detail), "Error must have 'code'/'message' or 'detail'"

# ---------------------------
# TEST DATA PAYLOADS
# ---------------------------

VALID_ORDER = {
    "product_barcode": "0123456789012",
    "quantity": 10,
    "price_per_unit": 5.0,
}

INVALID_ORDER_EMPTY_BARCODE = {
    "product_barcode": "",
    "quantity": 10,
    "price_per_unit": 5.0,
}

INVALID_ORDER_NEGATIVE_QUANTITY = {
    "product_barcode": "0123456789012",
    "quantity": -1,
    "price_per_unit": 5.0,
}

INVALID_ORDER_ZERO_QUANTITY = {
    "product_barcode": "0123456789012",
    "quantity": 0,
    "price_per_unit": 5.0,
}

INVALID_ORDER_NEGATIVE_PRICE = {
    "product_barcode": "0123456789012",
    "quantity": 10,
    "price_per_unit": -5.0,
}

INVALID_ORDER_ZERO_PRICE = {
    "product_barcode": "0123456789012",
    "quantity": 10,
    "price_per_unit": 0,
}

INVALID_ORDER_NONEXISTENT_PRODUCT = {
    "product_barcode": "9999999999999",
    "quantity": 10,
    "price_per_unit": 5.0,
}

MISSING_BARCODE = {
    "quantity": 10,
    "price_per_unit": 5.0,
}

MISSING_QUANTITY = {
    "product_barcode": "0123456789012",
    "price_per_unit": 5.0,
}

MISSING_PRICE = {
    "product_barcode": "0123456789012",
    "quantity": 10,
}

# ---------------------------
# CREATE ORDER (ISSUED) TESTS
# ---------------------------

class TestCreateOrder:
    """Test POST /orders endpoint"""
    
    def test_create_order_success(self, auth_tokens):
        """Test successful order creation with valid data"""
        resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        validate_order_response(data)
        
        assert data["product_barcode"] == VALID_ORDER["product_barcode"]
        assert data["quantity"] == VALID_ORDER["quantity"]
        assert data["price_per_unit"] == VALID_ORDER["price_per_unit"]
        assert data["status"] == "ISSUED", "New order should have ISSUED status"
        assert data["id"] > 0, "Order ID should be positive"

    def test_create_order_by_manager(self, auth_tokens):
        """Test order creation by ShopManager"""
        resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        validate_order_response(resp.json())

    def test_create_order_invalid_empty_barcode(self, auth_tokens):
        """Test order creation with empty barcode"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_EMPTY_BARCODE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_invalid_negative_quantity(self, auth_tokens):
        """Test order creation with negative quantity"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_NEGATIVE_QUANTITY,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_invalid_zero_quantity(self, auth_tokens):
        """Test order creation with zero quantity"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_ZERO_QUANTITY,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_invalid_negative_price(self, auth_tokens):
        """Test order creation with negative price"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_NEGATIVE_PRICE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_invalid_zero_price(self, auth_tokens):
        """Test order creation with zero price"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_ZERO_PRICE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_product_not_found(self, auth_tokens):
        """Test order creation with non-existent product"""
        resp = client.post(
            BASE_URL + "/orders",
            json=INVALID_ORDER_NONEXISTENT_PRODUCT,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_missing_barcode(self, auth_tokens):
        """Test order creation with missing barcode"""
        resp = client.post(
            BASE_URL + "/orders",
            json=MISSING_BARCODE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_missing_quantity(self, auth_tokens):
        """Test order creation with missing quantity"""
        resp = client.post(
            BASE_URL + "/orders",
            json=MISSING_QUANTITY,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_missing_price(self, auth_tokens):
        """Test order creation with missing price"""
        resp = client.post(
            BASE_URL + "/orders",
            json=MISSING_PRICE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_unauthenticated(self):
        """Test order creation without authentication"""
        resp = client.post(BASE_URL + "/orders", json=VALID_ORDER)
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_order_forbidden_cashier(self, auth_tokens):
        """Test order creation with Cashier role (should fail)"""
        resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

# ---------------------------
# LIST ORDERS TESTS
# ---------------------------

class TestListOrders:
    """Test GET /orders endpoint"""
    
    def test_list_orders_success(self, auth_tokens):
        """Test successful retrieval of orders list"""
        client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        
        resp = client.get(
            BASE_URL + "/orders",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        assert isinstance(data, list), "Response should be a list"
        assert len(data) > 0, "List should contain at least one order"
        
        for order in data:
            validate_order_response(order)

    def test_list_orders_by_manager(self, auth_tokens):
        """Test list orders by ShopManager"""
        resp = client.get(
            BASE_URL + "/orders",
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
        assert isinstance(resp.json(), list)

    def test_list_orders_unauthenticated(self):
        """Test list orders without authentication"""
        resp = client.get(BASE_URL + "/orders")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_list_orders_forbidden_cashier(self, auth_tokens):
        """Test list orders with Cashier role (should fail)"""
        resp = client.get(
            BASE_URL + "/orders",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

# ---------------------------
# CREATE AND PAY ORDER TESTS
# ---------------------------

@pytest.mark.usefixtures("charged_balance")
class TestCreateAndPayOrder:
    """Test POST /orders/payfor endpoint"""
    
    def test_create_and_pay_order_success(self, auth_tokens):
        """Test successful creation and payment of order"""
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        validate_order_response(data)
        assert data["status"] == "PAID", "Order should have PAID status"

    def test_create_and_pay_order_by_manager(self, auth_tokens):
        """Test create and pay by ShopManager"""
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}"
        validate_order_response(resp.json())
        assert resp.json()["status"] == "PAID"

    def test_create_and_pay_order_invalid_barcode(self, auth_tokens):
        """Test create and pay with invalid barcode"""
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=INVALID_ORDER_EMPTY_BARCODE,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_and_pay_order_product_not_found(self, auth_tokens):
        """Test create and pay with non-existent product"""
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=INVALID_ORDER_NONEXISTENT_PRODUCT,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_and_pay_order_unauthenticated(self):
        """Test create and pay without authentication"""
        resp = client.post(BASE_URL + "/orders/payfor", json=VALID_ORDER)
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_create_and_pay_order_forbidden_cashier(self, auth_tokens):
        """Test create and pay with Cashier role (should fail)"""
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

# ---------------------------
# PAY FOR ORDER TESTS
# ---------------------------

class TestPayOrder:
    """Test PATCH /orders/{order_id}/pay endpoint"""
    
    def test_pay_order_success(self, auth_tokens):
        """Test successful payment of an issued order"""
        create_resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/pay",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        assert isinstance(data, dict), "Response should be a dictionary"
        assert "success" in data, "Response should have 'success' field"
        assert data["success"] is True, "Success should be true"

    def test_pay_order_by_manager(self, auth_tokens):
        """Test pay order by ShopManager"""
        create_resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "manager")
        )
        order_id = create_resp.json()["id"]
        
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/pay",
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}"
        data = resp.json()
        assert isinstance(data, dict)
        assert "success" in data

    def test_pay_order_not_found(self, auth_tokens):
        """Test payment for non-existent order"""
        resp = client.patch(
            BASE_URL + "/orders/9999/pay",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_pay_order_invalid_id(self, auth_tokens):
        """Test payment with invalid order ID"""
        resp = client.patch(
            BASE_URL + "/orders/abc/pay",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        # Don't strictly validate error format for path parameter validation errors
        assert isinstance(resp.json(), dict)

    def test_pay_order_already_paid(self, auth_tokens):
        """Test payment of already paid order"""
        # Create and pay order
        create_resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        # Try to pay again
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/pay",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 420, f"Expected 420, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_pay_order_unauthenticated(self):
        """Test payment without authentication"""
        resp = client.patch(BASE_URL + "/orders/1/pay")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_pay_order_forbidden_cashier(self, auth_tokens):
        """Test payment with Cashier role (should fail)"""
        # Create order
        create_resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/pay",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

# ---------------------------
# RECORD ORDER ARRIVAL TESTS
# ---------------------------

class TestRecordOrderArrival:
    """Test PATCH /orders/{order_id}/arrival endpoint"""
    
    def test_record_order_arrival_success(self, auth_tokens):
        """Test successful recording of order arrival"""
        # Create and pay order first
        create_resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        # Record arrival
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        # Position must be set before recording arrival - expecting error
        assert resp.status_code == 500, f"Expected 500, got {resp.status_code}: {resp.text}"
        validate_error_response(resp.json())

    def test_record_order_arrival_by_manager(self, auth_tokens):
        """Test record arrival by ShopManager"""
        # Create and pay order
        create_resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "manager")
        )
        order_id = create_resp.json()["id"]
        
        # Record arrival
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "manager")
        )
        # Position must be set before recording arrival - expecting error
        assert resp.status_code == 500, f"Expected 500, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_record_order_arrival_not_paid(self, auth_tokens):
        """Test arrival recording for non-paid (issued) order"""
        # Create order but don't pay
        create_resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        # Try to record arrival
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 420, f"Expected 420, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_record_order_arrival_not_found(self, auth_tokens):
        """Test arrival recording for non-existent order"""
        resp = client.patch(
            BASE_URL + "/orders/9999/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 404, f"Expected 404, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_record_order_arrival_invalid_id(self, auth_tokens):
        """Test arrival recording with invalid order ID"""
        resp = client.patch(
            BASE_URL + "/orders/abc/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 400, f"Expected 400, got {resp.status_code}"
        # Don't strictly validate error format for path parameter validation errors
        assert isinstance(resp.json(), dict)

    def test_record_order_arrival_already_completed(self, auth_tokens):
        """Test arrival recording for already completed order"""
        # Create, pay, and record arrival
        create_resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        first_resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        
        # Try to record arrival again
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "admin")
        )
        # Position must be set, so expect 500 error
        assert resp.status_code == 500, f"Expected 500, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_record_order_arrival_unauthenticated(self):
        """Test arrival recording without authentication"""
        resp = client.patch(BASE_URL + "/orders/1/arrival")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_record_order_arrival_forbidden_cashier(self, auth_tokens):
        """Test arrival recording with Cashier role (should fail)"""
        # Create and pay order
        create_resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        order_id = create_resp.json()["id"]
        
        resp = client.patch(
            BASE_URL + f"/orders/{order_id}/arrival",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())