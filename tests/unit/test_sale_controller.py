import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.controllers.sale_controller import SaleController
from app.models.DTO.sale_dto import SaleDTO
from app.models.errors.notfound_error import NotFoundError

# We need to mock the DAO object that the repository returns
class MockSaleDAO:
    def __init__(self, id=1, status="OPEN", lines=[]):
        self.id = id
        self.status = status
        self.lines = lines
        self.created_at = "2023-01-01"
        self.closed_at = None
        self.discount_rate = 0.0

@pytest.mark.asyncio
async def test_start_sale_unit():
    # 1. Mock the Repository so we don't hit the DB
    with patch("app.controllers.sale_controller.SaleRepository") as MockRepo:
        mock_repo_instance = MockRepo.return_value
        
        # Setup the mock to return a fake DAO
        fake_dao = MockSaleDAO()
        mock_repo_instance.create_sale = AsyncMock(return_value=fake_dao)

        # 2. Run the Controller
        controller = SaleController()
        result = await controller.start_sale()

        # 3. Verify the result
        assert isinstance(result, SaleDTO)
        assert result.id == 1
        assert result.status == "OPEN"
        # Verify the repo was actually called
        mock_repo_instance.create_sale.assert_called_once()

@pytest.mark.asyncio
async def test_add_product_success():
    with patch("app.controllers.sale_controller.SaleRepository") as MockRepo:
        mock_repo_instance = MockRepo.return_value
        # Mock add_line to return True (Success)
        mock_repo_instance.add_line = AsyncMock(return_value=True)

        controller = SaleController()
        
        # Use a barcode that exists in your "fake_product_db" inside the controller
        result = await controller.add_product_to_sale(1, "123456789012", 2)
        
        assert result is True
        mock_repo_instance.add_line.assert_called_once()

@pytest.mark.asyncio
async def test_add_product_not_found():
    with patch("app.controllers.sale_controller.SaleRepository") as MockRepo:
        controller = SaleController()
        
        # Use a fake barcode NOT in your hardcoded list
        with pytest.raises(NotFoundError):
            await controller.add_product_to_sale(1, "999999999999", 1)