import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from decimal import Decimal

from app.controllers.balance_operations_controller import BalanceOperationController
from app.repositories.balance_operation_repository import BalanceOperationRepository
from app.models.DAO.balance_operation_dao import BalanceOperation, DebitOperation, CreditOperation
from app.models.balance_operation_type import OperationType
from app.models.errors.balance_operation_error import InsufficientBalanceError


# ---------------------------
# BALANCE OPERATIONS CONTROLLER TESTS
# ---------------------------

class TestBalanceOperationController:
    """Test the BalanceOperationController"""
    
    @pytest.mark.asyncio
    async def test_get_balance_returns_current_balance(self):
        """Test getting current balance"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        expected_balance = Decimal("1000.50")
        mock_repo.get_current_balance.return_value = expected_balance
        
        result = await controller.get_balance()
        
        # Assert - verify balance is returned correctly
        assert result is not None, "Result should not be None"
        assert result == expected_balance, f"Balance should be {expected_balance}"
        assert isinstance(result, Decimal), "Result should be Decimal type"
        mock_repo.get_current_balance.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_balance_zero(self):
        """Test getting balance when it's zero"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        mock_repo.get_current_balance.return_value = Decimal("0.00")
        
        result = await controller.get_balance()
        
        # Assert - verify zero balance is returned
        assert result is not None, "Result should not be None"
        assert result == Decimal("0.00"), "Balance should be 0.00"
        assert result == 0, "Balance value should be zero"
        mock_repo.get_current_balance.assert_called_once()

    @pytest.mark.asyncio
    async def test_reset_balance_positive(self):
        """Test resetting positive balance"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        mock_repo.get_current_balance.return_value = Decimal("500.00")
        mock_repo.create_debit.return_value = MagicMock()
        
        await controller.reset_balance()
        
        # Assert - verify balance was retrieved and debit was created
        mock_repo.get_current_balance.assert_called_once()
        mock_repo.create_debit.assert_called_once(), "Debit operation should be created for positive balance"
        
        # Verify debit amount is the negative of current balance
        call_args = mock_repo.create_debit.call_args
        assert call_args.args[0] == -Decimal("500.00"), "Debit amount should negate the balance"

    @pytest.mark.asyncio
    async def test_reset_balance_zero(self):
        """Test resetting zero balance"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        mock_repo.get_current_balance.return_value = Decimal("0.00")
        
        await controller.reset_balance()
        
        # Assert - verify no operations are created when balance is zero
        mock_repo.get_current_balance.assert_called_once()
        mock_repo.create_debit.assert_not_called(), "No debit should be created for zero balance"
        mock_repo.create_credit.assert_not_called(), "No credit should be created for zero balance"

    @pytest.mark.asyncio
    async def test_set_balance_positive(self):
        """Test setting positive balance"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        amount = Decimal("1500.00")
        mock_repo.create_credit.return_value = MagicMock()
        mock_repo.get_current_balance.return_value = amount
        
        result = await controller.set_balance(amount)
        
        # Assert - verify balance was set and credit operation was created
        assert result is not None, "Result should not be None"
        assert result == amount, f"Balance should be set to {amount}"
        assert isinstance(result, Decimal), "Result should be Decimal type"
        mock_repo.create_credit.assert_called_once(), "Credit operation should be created"
        
        # Verify credit amount matches the set amount
        call_args = mock_repo.create_credit.call_args
        assert call_args.args[0] == amount, "Credit amount should match set balance"

    @pytest.mark.asyncio
    async def test_set_balance_zero(self):
        """Test setting zero balance"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        mock_repo.get_current_balance.return_value = Decimal("0.00")
        
        result = await controller.set_balance(Decimal("0.00"))
        
        # Assert - verify zero balance is set without creating operations
        assert result is not None, "Result should not be None"
        assert result == Decimal("0.00"), "Balance should be 0.00"
        mock_repo.create_credit.assert_not_called(), "No credit should be created for zero amount"
        mock_repo.create_debit.assert_not_called(), "No debit should be created for zero amount"

    @pytest.mark.asyncio
    async def test_set_balance_decimal_precision(self):
        """Test setting balance with decimal precision"""
        mock_repo = AsyncMock(spec=BalanceOperationRepository)
        controller = BalanceOperationController()
        controller.repo = mock_repo
        
        amount = Decimal("999.99")
        mock_repo.create_credit.return_value = MagicMock()
        mock_repo.get_current_balance.return_value = amount
        
        result = await controller.set_balance(amount)
        
        # Assert - verify decimal precision is maintained
        assert result == Decimal("999.99"), "Decimal precision should be maintained"
        assert str(result) == "999.99", "String representation should be correct"
        mock_repo.create_credit.assert_called_once()


# ---------------------------
# BALANCE OPERATIONS REPOSITORY TESTS
# ---------------------------

class TestBalanceOperationRepository:
    """Test the BalanceOperationRepository"""
    
    @pytest.mark.asyncio
    async def test_get_current_balance_with_operations(self):
        """Test getting current balance with existing operations"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            mock_result = MagicMock()
            mock_result.one.return_value = (Decimal("1000.00"),)
            mock_session.execute.return_value = mock_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.get_current_balance()
            
            assert result == Decimal("1000.00")
            mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_current_balance_no_operations(self):
        """Test getting current balance when no operations exist"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            mock_result = MagicMock()
            mock_result.one.return_value = (None,)
            mock_session.execute.return_value = mock_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.get_current_balance()
            
            assert result == Decimal("0.00")

    @pytest.mark.asyncio
    async def test_create_credit_operation(self):
        """Test creating a credit operation"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            mock_session.begin.return_value.__aenter__.return_value = None
            mock_session.begin.return_value.__aexit__.return_value = None
            mock_session.in_transaction.return_value = False
            
            repo = BalanceOperationRepository()
            
            result = await repo.create_credit(Decimal("500.00"), "Test credit")
            
            assert isinstance(result, CreditOperation)
            assert result.amount == Decimal("500.00")
            assert result.description == "Test credit"

    @pytest.mark.asyncio
    async def test_create_debit_operation(self):
        """Test creating a debit operation with sufficient balance"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            mock_session.begin.return_value.__aenter__.return_value = None
            mock_session.begin.return_value.__aexit__.return_value = None
            mock_session.in_transaction.return_value = False
            
            mock_balance_result = MagicMock()
            mock_balance_result.one.return_value = (Decimal("1000.00"),)
            mock_session.execute.return_value = mock_balance_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.create_debit(Decimal("300.00"), "Test debit")
            
            assert isinstance(result, DebitOperation)
            assert result.amount == Decimal("300.00")
            assert result.description == "Test debit"

    @pytest.mark.asyncio
    async def test_list_operations_all(self):
        """Test listing all operations"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            operations = [
                CreditOperation(id=1, amount=Decimal("500.00"), description="Credit 1", date=datetime.now()),
                DebitOperation(id=2, amount=Decimal("100.00"), description="Debit 1", date=datetime.now()),
            ]
            
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = operations
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            mock_session.execute.return_value = mock_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.list_operations()
            
            assert len(result) == 2
            assert result[0].type == OperationType.CREDIT
            assert result[1].type == OperationType.DEBIT

    @pytest.mark.asyncio
    async def test_list_operations_by_credit_type(self):
        """Test listing operations filtered by CREDIT type"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            operations = [
                CreditOperation(id=1, amount=Decimal("500.00"), description="Credit 1", date=datetime.now()),
            ]
            
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = operations
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            mock_session.execute.return_value = mock_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.list_operations(op_type=OperationType.CREDIT)
            
            assert len(result) == 1
            assert result[0].type == OperationType.CREDIT

    @pytest.mark.asyncio
    async def test_list_operations_by_debit_type(self):
        """Test listing operations filtered by DEBIT type"""
        with patch('app.repositories.balance_operation_repository.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            operations = [
                DebitOperation(id=2, amount=Decimal("100.00"), description="Debit 1", date=datetime.now()),
            ]
            
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = operations
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            mock_session.execute.return_value = mock_result
            
            repo = BalanceOperationRepository()
            
            result = await repo.list_operations(op_type=OperationType.DEBIT)
            
            assert len(result) == 1
            assert result[0].type == OperationType.DEBIT


# ---------------------------
# BALANCE OPERATION DAO TESTS
# ---------------------------

class TestBalanceOperationDAO:
    """Test BalanceOperation DAO models"""
    
    def test_credit_operation_creation(self):
        """Test creating a CreditOperation"""
        now = datetime.now()
        op = CreditOperation(
            amount=Decimal("500.00"),
            description="Test credit",
            date=now
        )
        
        assert op.amount == Decimal("500.00")
        assert op.description == "Test credit"
        assert op.date == now
        assert op.type == OperationType.CREDIT

    def test_debit_operation_creation(self):
        """Test creating a DebitOperation"""
        now = datetime.now()
        op = DebitOperation(
            amount=Decimal("300.00"),
            description="Test debit",
            date=now
        )
        
        assert op.amount == Decimal("300.00")
        assert op.description == "Test debit"
        assert op.date == now
        assert op.type == OperationType.DEBIT

    def test_operation_with_id(self):
        """Test operation with assigned ID"""
        op = CreditOperation(
            id=42,
            amount=Decimal("100.00"),
            description="Test",
            date=datetime.now()
        )
        
        assert op.id == 42

    def test_operation_precision(self):
        """Test that operation amounts maintain decimal precision"""
        op = DebitOperation(
            amount=Decimal("123.45"),
            description="Precision test",
            date=datetime.now()
        )
        
        assert op.amount == Decimal("123.45")


# ---------------------------
# OPERATION TYPE ENUM TESTS
# ---------------------------

class TestOperationType:
    """Test OperationType enum"""
    
    def test_debit_type_value(self):
        """Test DEBIT type value"""
        assert OperationType.DEBIT.value == "debit"

    def test_credit_type_value(self):
        """Test CREDIT type value"""
        assert OperationType.CREDIT.value == "credit"

    def test_type_string_representation(self):
        """Test type string representation"""
        assert str(OperationType.DEBIT) == "OperationType.DEBIT"
        assert str(OperationType.CREDIT) == "OperationType.CREDIT"
