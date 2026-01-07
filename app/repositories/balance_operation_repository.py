from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import AsyncSessionLocal
from app.models.DAO.balance_operation_dao import (
    BalanceOperation,
    DebitOperation,
    CreditOperation,
)
from app.models.balance_operation_type import OperationType
from app.utils import find_or_throw_not_found, throw_insufficient_balance


class BalanceOperationRepository:

    def __init__(self, session: Optional[AsyncSession] = None):
        self._session = session

    @asynccontextmanager
    async def _get_session_scope(self) -> AsyncSession:
        if self._session:
            yield self._session
        else:
            async with AsyncSessionLocal() as session:
                yield session

    async def get_current_balance(self) -> Decimal:

        async with self._get_session_scope() as session:
            balance_expr = func.coalesce(
                func.sum(
                    case(
                        (
                            (BalanceOperation.type == OperationType.CREDIT),
                            BalanceOperation.amount
                        ),
                        (
                            (BalanceOperation.type == OperationType.DEBIT),
                            -BalanceOperation.amount
                        ),
                        else_=0
                    )
                ), 0
            )

            stmt = select(balance_expr)
            result = await session.execute(stmt)
            (balance_value,) = result.one()
            if balance_value is None:
                return Decimal("0.00")
            return Decimal(balance_value)

    async def list_operations(
        self,
        op_type: Optional[OperationType] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        order_desc: bool = True,
    ) -> Sequence[BalanceOperation]:
        async with self._get_session_scope() as session:
            stmt = select(BalanceOperation)

            if op_type is not None:
                stmt = stmt.filter(BalanceOperation.type == op_type)

            if from_date is not None:
                stmt = stmt.filter(BalanceOperation.date >= from_date)
            if to_date is not None:
                stmt = stmt.filter(BalanceOperation.date <= to_date)

            if order_desc:
                stmt = stmt.order_by(BalanceOperation.date.desc(), BalanceOperation.id.desc())
            else:
                stmt = stmt.order_by(BalanceOperation.date.asc(), BalanceOperation.id.asc())

            result = await session.execute(stmt)
            return result.scalars().all()


    async def get_operation_by_id(self, operation_id: int) -> BalanceOperation:
        async with self._get_session_scope() as session:
            op = await session.get(BalanceOperation, operation_id)
            find_or_throw_not_found(op, lambda _: True, "Operation not found")
            return op


    async def create_debit(self, amount: Decimal, description: str | None = None, date: Optional[datetime] = None) -> DebitOperation:
        balance = await self.get_current_balance()
        if amount > balance:
            throw_insufficient_balance()
        async with self._get_session_scope() as session:
            op = DebitOperation(amount=amount, description=description, date=(date or datetime.utcnow()))
            if session.in_transaction():
                session.add(op)
            else:
                async with session.begin():
                    session.add(op)
                    await session.flush()
                    await session.refresh(op)
            return op

    async def create_credit(self, amount: Decimal, description: str | None = None, date: Optional[datetime] = None) -> CreditOperation:
        op = CreditOperation(amount=amount, description=description, date=(date or datetime.utcnow()))
        async with self._get_session_scope() as session:
            if session.in_transaction():
                session.add(op)
            else:
                async with session.begin():
                    session.add(op)
                    await session.flush()
                    await session.refresh(op)
            return op
