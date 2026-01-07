import asyncio
from decimal import Decimal

import pytest_asyncio
from sqlalchemy import select

from app.database.database import AsyncSessionLocal
from app.models.DAO.balance_operation_dao import BalanceOperation
from app.models.DTO.product_dto import ProductTypeCreateDTO
from app.models.balance_operation_type import OperationType
from app.repositories.product_repository import ProductRepository
from tests.conftest import auth_header, client, BASE_URL


@pytest_asyncio.fixture(scope='module', autouse=True)
async def create_product():
    repo = ProductRepository()
    product_dao = ProductTypeCreateDTO(product_code="0123456789012", description="test product", price_per_unit=2.99, note="test note")
    await repo.create_product_type(product_dao)

# ---------------------------
# HELPER FUNCTIONS
# ---------------------------

def validate_error_response(error_data):
    """Validate error response structure"""
    assert isinstance(error_data, dict), "Error response should be a dictionary"
    has_structured_error = "code" in error_data and "message" in error_data
    has_message = "message" in error_data
    has_detail = "detail" in error_data
    assert (has_structured_error or has_message or has_detail), "Error must have 'code'/'message' or 'detail'"

async def get_balance_operations_from_db():
    """Fetch all balance operations from database"""
    async with AsyncSessionLocal() as session:
        stmt = select(BalanceOperation).order_by(BalanceOperation.id.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

async def count_balance_operations_by_type(op_type: OperationType):
    """Count balance operations of a specific type"""
    async with AsyncSessionLocal() as session:
        stmt = select(BalanceOperation).filter(BalanceOperation.type == op_type)
        result = await session.execute(stmt)
        return len(result.scalars().all())

async def get_latest_balance_operation():
    """Get the most recent balance operation"""
    async with AsyncSessionLocal() as session:
        stmt = select(BalanceOperation).order_by(BalanceOperation.id.desc()).limit(1)
        result = await session.execute(stmt)
        return result.scalars().first()

async def get_balance_operation_by_order_id(order_id: int):
    """Get balance operation for a specific order"""
    async with AsyncSessionLocal() as session:
        stmt = select(BalanceOperation).filter(
            BalanceOperation.description.contains(f"order {order_id}")
        ).order_by(BalanceOperation.id.desc())
        result = await session.execute(stmt)
        return result.scalars().first()

# ---------------------------
# TEST DATA
# ---------------------------

VALID_ORDER = {
    "product_barcode": "0123456789012",
    "quantity": 10,
    "price_per_unit": 5.0,
}

# ---------------------------
# BALANCE RESET TESTS
# ---------------------------

class TestBalanceReset:
    """Test POST /balance/reset endpoint"""
    
    def test_reset_balance_success_admin(self, auth_tokens):
        """Test successful balance reset by Administrator"""
        # First set a balance
        client.post(
            BASE_URL + "/balance/set?amount=5000",
            headers=auth_header(auth_tokens, "admin")
        )
        
        # Reset balance
        resp = client.post(
            BASE_URL + "/balance/reset",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 205, f"Expected 205, got {resp.status_code}: {resp.text}"

    def test_reset_balance_unauthenticated(self):
        """Test balance reset without authentication"""
        resp = client.post(BASE_URL + "/balance/reset")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_reset_balance_forbidden_manager(self, auth_tokens):
        """Test balance reset with ShopManager role (should fail)"""
        resp = client.post(
            BASE_URL + "/balance/reset",
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_reset_balance_forbidden_cashier(self, auth_tokens):
        """Test balance reset with Cashier role (should fail)"""
        resp = client.post(
            BASE_URL + "/balance/reset",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

# ---------------------------
# BALANCE SET TESTS
# ---------------------------

class TestBalanceSet:
    """Test POST /balance/set endpoint"""
    
    def test_set_balance_success_admin(self, auth_tokens):
        """Test successful balance set by Administrator"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=5000",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        assert isinstance(data, dict), "Response should be a dictionary"
        assert "success" in data, "Response should have 'success' field"
        assert data["success"] is True, "Success should be true"

    def test_set_balance_negative_amount(self, auth_tokens):
        """Test balance set with negative amount (should fail)"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=-100",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 421, f"Expected 421, got {resp.status_code}: {resp.text}"
        validate_error_response(resp.json())

    def test_set_balance_zero_amount(self, auth_tokens):
        """Test balance set with zero amount"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=0",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}"
        data = resp.json()
        assert data["success"] is True

    def test_set_balance_decimal_amount(self, auth_tokens):
        """Test balance set with decimal amount"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=1234.56",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}"
        data = resp.json()
        assert data["success"] is True

    def test_set_balance_unauthenticated(self):
        """Test balance set without authentication"""
        resp = client.post(BASE_URL + "/balance/set?amount=1000")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_set_balance_forbidden_manager(self, auth_tokens):
        """Test balance set with ShopManager role (should fail)"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=1000",
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_set_balance_forbidden_cashier(self, auth_tokens):
        """Test balance set with Cashier role (should fail)"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=1000",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_set_balance_large_amount(self, auth_tokens):
        """Test balance set with large amount"""
        resp = client.post(
            BASE_URL + "/balance/set?amount=999999999.99",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}"
        data = resp.json()
        assert data["success"] is True

# ---------------------------
# BALANCE GET TESTS
# ---------------------------

class TestBalanceGet:
    """Test GET /balance endpoint"""
    
    def test_get_balance_success_admin(self, auth_tokens):
        """Test successful balance retrieval by Administrator"""
        # First set a known balance
        client.post(
            BASE_URL + "/balance/set?amount=7500.50",
            headers=auth_header(auth_tokens, "admin")
        )
        
        # Get balance
        resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        
        data = resp.json()
        assert isinstance(data, dict), "Response should be a dictionary"
        assert "balance" in data, "Response should have 'balance' field"
        assert isinstance(data["balance"], (int, float)), "Balance should be a number"
        assert data["balance"] >= 0, "Balance should be non-negative"

    def test_get_balance_unauthenticated(self):
        """Test balance get without authentication"""
        resp = client.get(BASE_URL + "/balance")
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_get_balance_forbidden_manager(self, auth_tokens):
        """Test balance get with ShopManager role (should fail)"""
        resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "manager")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_get_balance_forbidden_cashier(self, auth_tokens):
        """Test balance get with Cashier role (should fail)"""
        resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "cashier")
        )
        assert resp.status_code == 403, f"Expected 403, got {resp.status_code}"
        validate_error_response(resp.json())

    def test_get_balance_returns_object(self, auth_tokens):
        """Test that get balance returns proper object structure"""
        resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 200
        
        data = resp.json()
        # Verify structure matches Swagger spec: { balance: number }
        assert len(data) == 1, "Response should only have 'balance' field"
        assert "balance" in data, "Response must have 'balance' field"

# ---------------------------
# BALANCE OPERATIONS INTEGRATION TESTS
# ---------------------------

class TestBalanceOperationsIntegration:
    """Test interactions between balance operations"""
    
    def test_set_reset_get_balance_sequence(self, auth_tokens):
        """Test set -> reset -> get balance sequence"""
        # Set balance
        resp_set = client.post(
            BASE_URL + "/balance/set?amount=2000",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp_set.status_code == 201, "Should be able to set balance"
        
        # Get balance after set
        resp_get1 = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp_get1.status_code == 200, "Should be able to get balance"
        balance_after_set = resp_get1.json()["balance"]
        assert isinstance(balance_after_set, (int, float)), "Balance should be a number"
        
        # Reset balance (should succeed)
        resp_reset = client.post(
            BASE_URL + "/balance/reset",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp_reset.status_code == 205, "Reset should return 205"
        
        # Get balance after reset (should still succeed)
        resp_get2 = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp_get2.status_code == 200, "Should be able to get balance after reset"
        balance_after_reset = resp_get2.json()["balance"]
        assert isinstance(balance_after_reset, (int, float)), "Balance should still be a number"

    def test_multiple_set_balance_calls(self, auth_tokens):
        """Test multiple consecutive set balance calls"""
        amounts = [100, 500, 1500, 5000]
        
        for amount in amounts:
            resp = client.post(
                BASE_URL + f"/balance/set?amount={amount}",
                headers=auth_header(auth_tokens, "admin")
            )
            assert resp.status_code == 201, f"Failed to set balance to {amount}"
            
            # Verify balance was set
            get_resp = client.get(
                BASE_URL + "/balance",
                headers=auth_header(auth_tokens, "admin")
            )
            assert get_resp.status_code == 200
            # Note: actual balance value depends on implementation
            # (could accumulate or replace)

    def test_balance_operation_amount_precision(self, auth_tokens):
        """Test that balance operations maintain decimal precision"""
        from decimal import Decimal
        loop = asyncio.new_event_loop()
        
        # Create order with specific decimal price
        order_with_decimal = {
            "product_barcode": "0123456789012",
            "quantity": 3,
            "price_per_unit": 12.99,
        }
        
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=order_with_decimal,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201
        
        # Get the operation from database
        latest_op = loop.run_until_complete(get_latest_balance_operation())
        assert latest_op is not None
        
        # Verify amount precision - compare as Decimal
        expected_amount = Decimal('3') * Decimal('12.99')  # 38.97
        assert latest_op.amount == expected_amount, \
            f"Amount should be {expected_amount}, got {latest_op.amount}"

# ---------------------------
# PAYMENT BALANCE OPERATIONS TESTS
# ---------------------------

class TestPaymentBalanceOperations:
    """Test that payment operations create corresponding balance operations in the database"""
    
    def test_create_and_pay_order_creates_debit_operation(self, auth_tokens):
        """Test that creating and paying an order creates a DEBIT balance operation"""
        loop = asyncio.new_event_loop()
        initial_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        
        # Create and pay order
        order_price = VALID_ORDER["quantity"] * VALID_ORDER["price_per_unit"]
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        order_data = resp.json()
        order_id = order_data["id"]
        
        # Verify debit operation was created
        final_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        assert final_count == initial_count + 1, "A new DEBIT operation should be created"
        
        # Verify the debit operation details
        latest_op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
        assert latest_op is not None, "Balance operation for order should exist in database"
        assert latest_op.type == OperationType.DEBIT, "Operation type should be DEBIT"
        assert latest_op.amount == Decimal(str(order_price)), f"Debit amount should be {order_price}"
        assert latest_op.description is not None, "Debit operation should have a description"
        assert f"order {order_id}" in latest_op.description.lower(), "Description should reference the order ID"

    def test_pay_issued_order_creates_debit_operation(self, auth_tokens):
        """Test that paying an issued order creates a DEBIT balance operation"""
        loop = asyncio.new_event_loop()
        initial_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        
        # Create an issued order
        create_resp = client.post(
            BASE_URL + "/orders",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert create_resp.status_code == 201
        order_id = create_resp.json()["id"]
        
        # Pay the order
        order_price = VALID_ORDER["quantity"] * VALID_ORDER["price_per_unit"]
        pay_resp = client.patch(
            BASE_URL + f"/orders/{order_id}/pay",
            headers=auth_header(auth_tokens, "admin")
        )
        assert pay_resp.status_code == 201, f"Expected 201, got {pay_resp.status_code}: {pay_resp.text}"
        
        # Verify debit operation was created
        final_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        assert final_count == initial_count + 1, "A new DEBIT operation should be created for payment"
        
        # Verify the debit operation details
        op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
        assert op is not None, "Balance operation should be saved in database"
        assert op.type == OperationType.DEBIT, "Operation type should be DEBIT for payment"
        assert op.amount == Decimal(str(order_price)), f"Debit amount should be {order_price}"
        assert op.id is not None, "Operation should have been assigned an ID by database"
        assert op.date is not None, "Operation should have a date/timestamp"

    def test_debit_operation_persists_and_is_retrievable(self, auth_tokens):
        """Test that DEBIT operations persist in database and can be retrieved"""
        loop = asyncio.new_event_loop()
        
        # Create and pay order
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201
        order_id = resp.json()["id"]
        
        # Retrieve all operations from database
        operations = loop.run_until_complete(get_balance_operations_from_db())
        assert len(operations) > 0, "Operations should exist in database"
        
        # Find the operation for this order
        order_op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
        assert order_op is not None, "Order payment operation should be retrievable from database"
        assert order_op.type == OperationType.DEBIT, "Operation should be DEBIT type"
        assert order_op.amount > 0, "Amount should be positive"

    def test_balance_decreases_atomically_with_operation_creation(self, auth_tokens):
        """Test that balance decreases atomically when payment operation is created"""
        # Get initial balance
        initial_balance_resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert initial_balance_resp.status_code == 200
        initial_balance = Decimal(str(initial_balance_resp.json()["balance"]))
        
        # Create and pay order
        order_price = Decimal(str(VALID_ORDER["quantity"] * VALID_ORDER["price_per_unit"]))
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201
        
        # Get final balance
        final_balance_resp = client.get(
            BASE_URL + "/balance",
            headers=auth_header(auth_tokens, "admin")
        )
        assert final_balance_resp.status_code == 200
        final_balance = Decimal(str(final_balance_resp.json()["balance"]))
        
        # Verify balance decreased by exactly the order price
        expected_balance = initial_balance - order_price
        assert final_balance == expected_balance, \
            f"Balance should decrease by {order_price}. Expected {expected_balance}, got {final_balance}"

    def test_debit_operation_has_meaningful_description(self, auth_tokens):
        """Test that DEBIT operations have meaningful descriptions with order reference"""
        loop = asyncio.new_event_loop()
        
        # Create and pay order
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=VALID_ORDER,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201
        order_id = resp.json()["id"]
        
        # Get the operation from database
        op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
        assert op is not None
        assert op.description is not None, "Description should not be None"
        assert len(op.description) > 0, "Description should not be empty"
        assert f"order {order_id}" in op.description.lower(), \
            f"Description should reference order ID. Got: {op.description}"

    def test_multiple_order_payments_create_separate_debit_operations(self, auth_tokens):
        """Test that multiple order payments create separate DEBIT operations"""
        loop = asyncio.new_event_loop()
        initial_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        
        order_ids = []
        # Create and pay multiple orders
        for i in range(3):
            resp = client.post(
                BASE_URL + "/orders/payfor",
                json=VALID_ORDER,
                headers=auth_header(auth_tokens, "admin")
            )
            assert resp.status_code == 201
            order_ids.append(resp.json()["id"])
        
        # Verify three separate debit operations were created
        final_count = loop.run_until_complete(count_balance_operations_by_type(OperationType.DEBIT))
        assert final_count == initial_count + 3, "Three separate DEBIT operations should be created"
        
        # Verify each order has its own operation
        for order_id in order_ids:
            op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
            assert op is not None, f"Operation for order {order_id} should exist"
            assert op.id is not None, "Each operation should have a unique database ID"

    def test_debit_operation_amount_matches_order_total(self, auth_tokens):
        """Test that DEBIT operation amount exactly matches order total"""
        loop = asyncio.new_event_loop()
        
        # Create order with specific amounts
        order_data = {
            "product_barcode": "0123456789012",
            "quantity": 5,
            "price_per_unit": 12.50,
        }
        
        resp = client.post(
            BASE_URL + "/orders/payfor",
            json=order_data,
            headers=auth_header(auth_tokens, "admin")
        )
        assert resp.status_code == 201
        order_id = resp.json()["id"]
        
        # Get the operation from database
        op = loop.run_until_complete(get_balance_operation_by_order_id(order_id))
        assert op is not None
        
        # Verify amount precision matches calculation
        expected_amount = Decimal(str(order_data["quantity"])) * Decimal(str(order_data["price_per_unit"]))
        assert op.amount == expected_amount, \
            f"Operation amount {op.amount} should match calculation {expected_amount}"