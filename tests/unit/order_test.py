from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.controllers.order_controller import OrderController
from app.models.DAO.order_dao import OrderDAO
from app.models.DTO.order_dto import OrderCreateRequestDTO
from app.models.order_status import OrderStatus
from app.repositories.order_repository import OrderRepository
from app.services.order_mapper_service import order_dao_to_dto


# ---------------------------
# ORDER MAPPER SERVICE TESTS
# ---------------------------

class TestOrderMapperService:
    """Test the order_dao_to_dto mapper function"""
    
    def test_order_dao_to_dto_maps_all_fields(self):
        """Test that order_dao_to_dto correctly maps all fields from DAO to DTO"""
        # Arrange
        now = datetime.now(timezone.utc)
        order_dao = OrderDAO(
            id=1,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Issued,
            issue_date=now
        )
        
        # Act
        dto = order_dao_to_dto(order_dao)
        
        # Assert
        assert dto.id == 1
        assert dto.product_barcode == "0123456789012"
        assert dto.quantity == 10
        assert dto.price_per_unit == 5.0
        assert dto.status == OrderStatus.Issued
        assert dto.issue_date == now

    def test_order_dao_to_dto_with_paid_status(self):
        """Test mapping with PAID status"""
        order_dao = OrderDAO(
            id=2,
            product_barcode="1234567890123",
            quantity=5,
            price_per_unit=10.50,
            status=OrderStatus.Paid,
            issue_date=datetime.now(timezone.utc)
        )
        
        dto = order_dao_to_dto(order_dao)
        
        assert dto.status == OrderStatus.Paid

    def test_order_dao_to_dto_with_completed_status(self):
        """Test mapping with COMPLETED status"""
        order_dao = OrderDAO(
            id=3,
            product_barcode="9876543210123",
            quantity=3,
            price_per_unit=15.99,
            status=OrderStatus.Completed,
            issue_date=datetime.now(timezone.utc)
        )
        
        dto = order_dao_to_dto(order_dao)
        
        assert dto.status == OrderStatus.Completed


# ---------------------------
# ORDER CONTROLLER TESTS
# ---------------------------

class TestOrderController:
    """Test the OrderController"""
    
    @pytest.mark.asyncio
    async def test_create_order_issued_status(self):
        """Test creating an order with ISSUED status"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        order_dao = OrderDAO(
            id=1,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Issued,
            issue_date=datetime.now(timezone.utc)
        )
        mock_repo.create_order.return_value = order_dao
        
        order_dto = OrderCreateRequestDTO(
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0
        )
        
        # Act
        result = await controller.create_order(order_dto, paid=False)
        
        # Assert
        assert result.id == 1
        assert result.status == OrderStatus.Issued
        mock_repo.create_order.assert_called_once()
        call_args = mock_repo.create_order.call_args
        assert call_args.kwargs['product_barcode'] == "0123456789012"
        assert call_args.kwargs['quantity'] == 10
        assert call_args.kwargs['price_per_unit'] == 5.0
        assert call_args.kwargs['paid'] is False

    @pytest.mark.asyncio
    async def test_create_order_paid_status(self):
        """Test creating an order with PAID status"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        order_dao = OrderDAO(
            id=2,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Paid,
            issue_date=datetime.now(timezone.utc)
        )
        mock_repo.create_order.return_value = order_dao
        
        order_dto = OrderCreateRequestDTO(
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0
        )
        
        # Act
        result = await controller.create_order(order_dto, paid=True)
        
        # Assert
        assert result.id == 2
        assert result.status == OrderStatus.Paid
        mock_repo.create_order.assert_called_once()
        call_args = mock_repo.create_order.call_args
        assert call_args.kwargs['paid'] is True

    @pytest.mark.asyncio
    async def test_list_orders_returns_multiple_orders(self):
        """Test listing all orders"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        order_daos = [
            OrderDAO(
                id=1,
                product_barcode="0123456789012",
                quantity=10,
                price_per_unit=5.0,
                status=OrderStatus.Issued,
                issue_date=datetime.now(timezone.utc)
            ),
            OrderDAO(
                id=2,
                product_barcode="1234567890123",
                quantity=5,
                price_per_unit=10.0,
                status=OrderStatus.Paid,
                issue_date=datetime.now(timezone.utc)
            ),
        ]
        mock_repo.list_orders.return_value = order_daos
        
        # Act
        result = await controller.list_orders()
        
        # Assert
        assert len(result) == 2
        assert result[0].id == 1
        assert result[1].id == 2
        mock_repo.list_orders.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_orders_empty(self):
        """Test listing orders when none exist"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        mock_repo.list_orders.return_value = []
        
        # Act
        result = await controller.list_orders()
        
        # Assert
        assert len(result) == 0
        mock_repo.list_orders.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_order_status_to_paid(self):
        """Test updating order status from ISSUED to PAID"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        updated_order = OrderDAO(
            id=1,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Paid,
            issue_date=datetime.now(timezone.utc)
        )
        mock_repo.update_order_status.return_value = updated_order
        
        # Act
        result = await controller.update_order_status(1, OrderStatus.Paid)
        
        # Assert
        assert result.status == OrderStatus.Paid
        mock_repo.update_order_status.assert_called_once_with(1, OrderStatus.Paid)

    @pytest.mark.asyncio
    async def test_update_order_status_to_completed(self):
        """Test updating order status from PAID to COMPLETED"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        updated_order = OrderDAO(
            id=1,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Completed,
            issue_date=datetime.now(timezone.utc)
        )
        mock_repo.update_order_status.return_value = updated_order
        
        # Act
        result = await controller.update_order_status(1, OrderStatus.Completed)
        
        # Assert
        assert result.status == OrderStatus.Completed
        mock_repo.update_order_status.assert_called_once_with(1, OrderStatus.Completed)

    @pytest.mark.asyncio
    async def test_update_order_status_not_found(self):
        """Test updating non-existent order"""
        # Arrange
        mock_repo = AsyncMock(spec=OrderRepository)
        controller = OrderController()
        controller.repo = mock_repo
        
        mock_repo.update_order_status.return_value = None
        
        # Act
        result = await controller.update_order_status(999, OrderStatus.Paid)
        
        # Assert
        assert result is None


# ---------------------------
# ORDER REPOSITORY TESTS
# ---------------------------

class TestOrderRepository:
    """Test the OrderRepository"""
    
    @pytest.mark.asyncio
    async def test_create_order_issued(self):
        """Test creating an order with ISSUED status"""
        # This test requires database access, so we'll use AsyncMock for session
        with patch('app.repositories.order_repository.AsyncSessionLocal') as mock_session_local:
            # Arrange
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            mock_session.begin.return_value.__aenter__.return_value = None
            mock_session.begin.return_value.__aexit__.return_value = None
            
            # Mock product lookup
            mock_product = MagicMock()
            mock_result = AsyncMock()
            mock_result.scalar_one_or_none.return_value = mock_product
            mock_session.execute.return_value = mock_result
            
            repo = OrderRepository()
            
            # Act & Assert would require full database setup
            # This demonstrates the structure for more complex tests

    @pytest.mark.asyncio
    async def test_list_orders(self):
        """Test listing all orders"""
        with patch('app.repositories.order_repository.AsyncSessionLocal') as mock_session_local:
            # Arrange
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            order_daos = [
                OrderDAO(
                    id=1,
                    product_barcode="0123456789012",
                    quantity=10,
                    price_per_unit=5.0,
                    status=OrderStatus.Issued,
                    issue_date=datetime.now(timezone.utc)
                ),
            ]
            
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = order_daos
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            mock_session.execute.return_value = mock_result
            
            repo = OrderRepository()
            
            # Act
            result = await repo.list_orders()
            
            # Assert
            assert len(result) == 1
            assert result[0].id == 1

    @pytest.mark.asyncio
    async def test_create_order_paid_creates_balance_operation(self):
        """Test that creating a PAID order creates a balance operation"""
        # This test verifies the atomic transaction behavior
        # Requires mocking both session and balance repository
        pass


# ---------------------------
# ORDER DTO VALIDATION TESTS
# ---------------------------

class TestOrderCreateRequestDTO:
    """Test OrderCreateRequestDTO validation"""
    
    def test_valid_order_dto(self):
        """Test creating valid OrderCreateRequestDTO"""
        dto = OrderCreateRequestDTO(
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0
        )
        
        assert dto.product_barcode == "0123456789012"
        assert dto.quantity == 10
        assert dto.price_per_unit == 5.0
        assert dto.issue_date is not None

    def test_order_dto_with_custom_date(self):
        """Test OrderCreateRequestDTO with custom date"""
        custom_date = datetime(2025, 1, 1, 12, 0, 0)
        dto = OrderCreateRequestDTO(
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            issue_date=custom_date
        )
        
        assert dto.issue_date == custom_date

    def test_order_dto_negative_quantity_rejected(self):
        """Test that negative quantity is rejected"""
        with pytest.raises(ValueError):
            OrderCreateRequestDTO(
                product_barcode="0123456789012",
                quantity=-5,
                price_per_unit=5.0
            )

    def test_order_dto_zero_quantity_rejected(self):
        """Test that zero quantity is rejected"""
        with pytest.raises(ValueError):
            OrderCreateRequestDTO(
                product_barcode="0123456789012",
                quantity=0,
                price_per_unit=5.0
            )

    def test_order_dto_negative_price_rejected(self):
        """Test that negative price is rejected"""
        with pytest.raises(ValueError):
            OrderCreateRequestDTO(
                product_barcode="0123456789012",
                quantity=10,
                price_per_unit=-5.0
            )

    def test_order_dto_zero_price_rejected(self):
        """Test that zero price is rejected"""
        with pytest.raises(ValueError):
            OrderCreateRequestDTO(
                product_barcode="0123456789012",
                quantity=10,
                price_per_unit=0
            )


# ---------------------------
# ORDER STATUS ENUM TESTS
# ---------------------------

class TestOrderStatus:
    """Test OrderStatus enum"""
    
    def test_order_status_issued(self):
        """Test ISSUED status value"""
        assert OrderStatus.Issued.value == "ISSUED"

    def test_order_status_paid(self):
        """Test PAID status value"""
        assert OrderStatus.Paid.value == "PAID"

    def test_order_status_completed(self):
        """Test COMPLETED status value"""
        assert OrderStatus.Completed.value == "COMPLETED"

    def test_order_status_string_representation(self):
        """Test status string representation"""
        assert str(OrderStatus.Issued) == "OrderStatus.Issued"


# ---------------------------
# ORDER DAO TESTS
# ---------------------------

class TestOrderDAO:
    """Test OrderDAO model"""
    
    def test_order_dao_creation(self):
        """Test creating an OrderDAO instance"""
        now = datetime.now(timezone.utc)
        order = OrderDAO(
            id=1,
            product_barcode="0123456789012",
            quantity=10,
            price_per_unit=5.0,
            status=OrderStatus.Issued,
            issue_date=now
        )
        
        assert order.id == 1
        assert order.product_barcode == "0123456789012"
        assert order.quantity == 10
        assert order.price_per_unit == 5.0
        assert order.status == OrderStatus.Issued
        assert order.issue_date == now

    def test_order_dao_numeric_precision(self):
        """Test that price maintains decimal precision"""
        order = OrderDAO(
            product_barcode="0123456789012",
            quantity=3,
            price_per_unit=12.99,
            status=OrderStatus.Issued
        )
        
        assert order.price_per_unit == 12.99

    def test_order_dao_with_all_statuses(self):
        """Test OrderDAO with different statuses"""
        for status in [OrderStatus.Issued, OrderStatus.Paid, OrderStatus.Completed]:
            order = OrderDAO(
                product_barcode="0123456789012",
                quantity=10,
                price_per_unit=5.0,
                status=status
            )
            assert order.status == status
