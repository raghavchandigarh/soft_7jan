from datetime import datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.models.DAO.order_dao import OrderDAO
from app.models.DAO.product_dao import ProductTypeDAO
from app.models.order_status import OrderStatus
from app.repositories.balance_operation_repository import BalanceOperationRepository
from app.utils import find_or_throw_not_found, throw_invalid_status_if_not_matched, throw_position_required


class OrderRepository:

    def __init__(self, session: Optional[AsyncSession] = None):
        self._session = session

    async def _get_session(self) -> AsyncSession:
        return self._session or AsyncSessionLocal()

    async def create_order(self, product_barcode: str, quantity: int, price_per_unit: float, issue_date: datetime, paid: bool) -> OrderDAO:
        async with await self._get_session() as session:
            async with session.begin():
                stmt = select(ProductTypeDAO).filter(ProductTypeDAO.product_code == product_barcode)

                result = await session.execute(stmt)
                existing_product = result.scalar_one_or_none()

                find_or_throw_not_found(
                    [existing_product,] if existing_product else None,
                    lambda _: True,
                    f"Product not found"
                )

                order = OrderDAO(product_barcode=product_barcode,
                                quantity=quantity,
                                price_per_unit=price_per_unit,
                                issue_date=issue_date,
                                status=OrderStatus.Paid if paid else OrderStatus.Issued)
                session.add(order)
                await session.flush()

                if paid:
                    balance_repo = BalanceOperationRepository(session)

                    amount = Decimal(str(price_per_unit)) * quantity

                    await balance_repo.create_debit(
                        amount=amount,
                        description=f"Payment to supplier for order {order.id}",
                        date=datetime.utcnow()
                    )
                await session.flush()
                await session.refresh(order)
            return order

    async def list_orders(self) -> Sequence[OrderDAO]:
        async with await self._get_session() as session:
            result = await session.execute(select(OrderDAO))
            return result.scalars().all()

    async def update_order_status(self, order_id: int, new_status: OrderStatus) -> OrderDAO | None:

        async with await self._get_session() as session:
            async with session.begin():
                order = await session.get(OrderDAO, order_id)
                find_or_throw_not_found([order,] if order else None,
                                        lambda _: True,
                                        f"Order not found")

                match new_status:
                    case OrderStatus.Paid:
                        expected_status = OrderStatus.Issued
                    case OrderStatus.Completed:
                        expected_status = OrderStatus.Paid
                    case _:
                        expected_status = None
                throw_invalid_status_if_not_matched(
                    [order],
                    lambda _: True if order.status != expected_status else False,
                    f"Order was not {expected_status.value}"
                )

                order.status = new_status

                if new_status == OrderStatus.Paid:
                    balance_repo = BalanceOperationRepository(session)

                    amount = Decimal(str(order.price_per_unit)) * order.quantity

                    await balance_repo.create_debit(
                        amount=amount,
                        description=f"Payment to supplier for order {order.id}",
                        date=datetime.utcnow()
                    )

                if new_status == OrderStatus.Completed:
                    stmt = select(ProductTypeDAO).filter(ProductTypeDAO.product_code == order.product_barcode)

                    result = await session.execute(stmt)
                    existing_product = result.scalar_one_or_none()

                    find_or_throw_not_found(
                        [existing_product, ] if existing_product else None,
                        lambda _: True,
                        f"Product not found"
                    )
                    if not existing_product.position:
                        throw_position_required()

                await session.flush()
                await session.refresh(order)
            return order