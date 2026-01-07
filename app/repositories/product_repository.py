from contextlib import asynccontextmanager
from typing import Optional, Sequence
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.models.DAO.product_dao import ProductTypeDAO
from app.models.DAO.sale_dao import SaleDAO, SaleLineDAO
from app.models.DTO.product_dto import ProductTypeCreateDTO, ProductTypeUpdateDTO
from app.models.errors.conflict_error import ConflictError
from app.models.errors.notfound_error import NotFoundError
from app.models.errors.bad_request import BadRequestError
from app.models.errors.product_error import InvalidStateError
from app.models.DAO.return_dao import ReturnDAO, ReturnLineDAO
from app.models.DAO.order_dao import OrderDAO


class ProductRepository:
    """Repository for product type database operations"""

    def __init__(self, session: Optional[AsyncSession] = None):
        self._session = session

    @asynccontextmanager
    async def _get_session(self) -> AsyncSession:
        if self._session:
            yield self._session
        else:
            async with AsyncSessionLocal() as session:
                yield session

    async def create_product_type(self, product_type: ProductTypeCreateDTO) -> ProductTypeDAO:
        """
        Create a new product type.
        Validates that the product code is unique before insertion.
        """
        async with self._get_session() as session:
            async with session.begin():
                # Check if product code already exists
                result = await session.execute(
                    select(ProductTypeDAO).filter(ProductTypeDAO.product_code == product_type.product_code)
                )
                existing = result.scalar_one_or_none()

                if existing:
                    raise ConflictError("Product with this product code already exists")

                # Create new product type
                new_product_type = ProductTypeDAO(**product_type.model_dump(by_alias=False))
                session.add(new_product_type)

            await session.refresh(new_product_type)
            return new_product_type

    async def get_all_product_types(self) -> Sequence[ProductTypeDAO]:
        """
        Retrieve all product types from the database
        """
        async with self._get_session() as session:
            result = await session.execute(select(ProductTypeDAO))
            return result.scalars().all()

    async def get_product_type_by_id(self, product_type_id: int) -> ProductTypeDAO:
        """
        Get a product type by its ID.
        Raises NotFoundError if the product type does not exist.
        """
        async with self._get_session() as session:
            result = await session.execute(
                select(ProductTypeDAO).filter(ProductTypeDAO.id == product_type_id)
            )
            product = result.scalar_one_or_none()

            if not product:
                raise NotFoundError("Product type not found")

            return product

    async def get_product_type_by_product_code(self, product_code: str) -> Optional[ProductTypeDAO]:
        """
        Get a product type by its product code (barcode)
        """
        async with self._get_session() as session:
            result = await session.execute(
                select(ProductTypeDAO).filter(ProductTypeDAO.product_code == product_code)
            )
            return result.scalar_one_or_none()

    async def get_product_type_by_barcode(self, barcode: str) -> ProductTypeDAO:
        """
        Get a product type by its barcode.
        Raises NotFoundError if the product type does not exist.
        Raises BadRequestError if barcode format is invalid.
        """
        # Validate barcode format (12-14 digits)
        if not re.match(r'^\d{12,14}$', barcode):
            raise BadRequestError("Invalid barcode format: must be 12-14 digits")

        async with await self._get_session() as session:
            result = await session.execute(
                select(ProductTypeDAO).filter(ProductTypeDAO.product_code == barcode)
            )
            product = result.scalar_one_or_none()

            if not product:
                raise NotFoundError("Product type not found")

            return product

    async def search_by_description(self, query: Optional[str]) -> Sequence[ProductTypeDAO]:
        """
        Search product types by description (case-insensitive partial match).
        If query is None or empty, returns all products.
        """
        async with await self._get_session() as session:
            if query:
                result = await session.execute(
                    select(ProductTypeDAO).filter(ProductTypeDAO.description.ilike(f"%{query}%"))
                )
            else:
                result = await session.execute(select(ProductTypeDAO))

            return result.scalars().all()

    async def search_product_types(self, product_code: Optional[str], description: Optional[str]) -> Sequence[
        ProductTypeDAO]:
        """
        Search product types by product code and/or description.
        Both searches are case-insensitive and support partial matches.
        """
        async with self._get_session() as session:
            query = select(ProductTypeDAO)

            if product_code:
                query = query.filter(ProductTypeDAO.product_code.ilike(f"%{product_code}%"))
            if description:
                query = query.filter(ProductTypeDAO.description.ilike(f"%{description}%"))

            result = await session.execute(query)
            return result.scalars().all()

    async def update_product_type(self, product_type_id: int,
                                  product_type_update: ProductTypeUpdateDTO) -> ProductTypeDAO:
        """
        Update an existing product type with partial data.
        Only updates fields that are provided in the DTO.
        Validates barcode uniqueness if changed.
        Barcode can only be updated if product has NO sales, orders, or returns (swagger requirement).
        """
        async with self._get_session() as session:
            async with session.begin():
                # Get existing product
                result = await session.execute(
                    select(ProductTypeDAO).filter(ProductTypeDAO.id == product_type_id)
                )
                product_type = result.scalar_one_or_none()

                if not product_type:
                    raise NotFoundError("Product type not found")

                # Get update data
                update_data = product_type_update.model_dump(exclude_unset=True, by_alias=False)

                # If product_code is being changed, validate it
                if 'product_code' in update_data and update_data['product_code'] != product_type.product_code:
                    # Validate barcode format
                    import re
                    if not re.match(r'^\d{12,14}$', update_data['product_code']):
                        raise BadRequestError("barcode must be a string of 12-14 digits")

                    # Check if new barcode is already in use
                    result = await session.execute(
                        select(ProductTypeDAO).filter(ProductTypeDAO.product_code == update_data['product_code'])
                    )
                    existing = result.scalar_one_or_none()
                    if existing:
                        raise ConflictError("Product with this product code already exists")

                    # Check if product has associated sales/orders/returns (swagger requirement)
                    await self._check_product_associations(session, product_type.product_code)

                # Apply updates
                for key, value in update_data.items():
                    setattr(product_type, key, value)

            await session.refresh(product_type)
            return product_type

    async def update_position(self, product_type_id: int, position: str) -> ProductTypeDAO:
        """
        Update or clear the position of a product type.
        Position must match pattern <digits>-<letters>-<digits> or be empty string to clear.
        Raises ConflictError if position is already in use by another product.
        """
        import re

        async with self._get_session() as session:
            async with session.begin():
                # Validate position format if not empty
                if position and not re.match(r'^\d+-[A-Za-z]+-\d+$', position):
                    raise BadRequestError("Position must match pattern <digits>-<letters>-<digits>")

                # Check if position is already in use by another product
                if position:
                    result = await session.execute(
                        select(ProductTypeDAO).filter(
                            ProductTypeDAO.position == position,
                            ProductTypeDAO.id != product_type_id
                        )
                    )
                    existing = result.scalar_one_or_none()
                    if existing:
                        raise ConflictError("Position already in use")

                # Get product to update
                result = await session.execute(
                    select(ProductTypeDAO).filter(ProductTypeDAO.id == product_type_id)
                )
                product_type = result.scalar_one_or_none()

                if not product_type:
                    raise NotFoundError("Product type not found")

                # Update position (empty string becomes None)
                product_type.position = position if position else None

            await session.refresh(product_type)
            return product_type

    async def update_quantity(self, product_code: int, quantity_delta: int) -> ProductTypeDAO:
        """
        Increase or decrease the quantity of a product type.
        Uses row locking to prevent race conditions.
        """
        async with self._get_session() as session:
            # Helper function to perform the logic within a transaction context
            async def _perform_update(session: AsyncSession):
                result = await session.execute(
                    select(ProductTypeDAO)
                    .filter(ProductTypeDAO.product_code == str(product_code))
                    .with_for_update()
                )
                product_type = result.scalar_one_or_none()

                if not product_type:
                    raise NotFoundError("Product type not found")

                new_quantity = product_type.quantity + quantity_delta

                if new_quantity < 0:
                    raise BadRequestError("Insufficient quantity")

                product_type.quantity = new_quantity
                await session.flush()
                return product_type

            if session.in_transaction():
                return await _perform_update(session)
            else:
                async with session.begin():
                    return await _perform_update(session)

    async def delete_product_type(self, product_type_id: int) -> None:
        """
        Delete a product type by its ID.
        Raises NotFoundError if the product type does not exist.
        Raises InvalidStateError (420) if product has associated sales/orders/returns (swagger requirement).
        """
        async with self._get_session() as session:
            async with session.begin():
                # Get existing product
                result = await session.execute(
                    select(ProductTypeDAO).filter(ProductTypeDAO.id == product_type_id)
                )
                product_type = result.scalar_one_or_none()

                if not product_type:
                    raise NotFoundError("Product type not found")

                # Check if product has associated sales/orders/returns (swagger requirement)
                await self._check_product_associations(session, product_type.product_code)

                await session.delete(product_type)

    async def _check_product_associations(self, session: AsyncSession, product_code: str) -> None:
        """
        Check if a product has associated sales, orders, or returns.
        Raises InvalidStateError (420) if associations exist.

        Based on swagger requirements:
        - Orders: cannot update/delete if status in [ISSUED, PAID, COMPLETED]
        - Sales: cannot update/delete if status in [OPEN, PENDING, PAID]
        - Returns: cannot update/delete if status in [OPEN, CLOSED, REIMBURSED]

        This method tries to import and check the related models. If they don't exist yet,
        the checks are skipped (allows development without teammates' code).
        """
        result = await session.execute(
            select(OrderDAO).filter(
                OrderDAO.product_barcode == product_code,
                OrderDAO.status.in_(['ISSUED', 'PAID', 'COMPLETED'])
            )
        )
        if result.scalar_one_or_none():
            raise InvalidStateError("Product has associated orders")

        # Check sale_items table for product
        result = await session.execute(
            select(SaleLineDAO)
            .join(SaleDAO)
            .filter(
                SaleLineDAO.product_barcode == product_code,
                SaleDAO.status.in_(['OPEN', 'PENDING', 'PAID'])
            )
        )
        if result.scalar_one_or_none():
            raise InvalidStateError("Product has associated sales")



        # Check return_items table for product
        result = await session.execute(
            select(ReturnLineDAO)
            .join(ReturnDAO)
            .filter(
                ReturnLineDAO.product_barcode == product_code,
                ReturnDAO.status.in_(['OPEN', 'CLOSED', 'REIMBURSED'])
            )
        )
        if result.scalar_one_or_none():
            raise InvalidStateError("Product has associated returns")