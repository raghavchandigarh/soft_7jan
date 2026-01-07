from decimal import Decimal
from http.client import HTTPException
from app.models.DAO.product_dao import ProductTypeDAO
from app.models.DAO.sale_dao import SaleDAO
from app.models.sale_status import SaleStatus
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select
from app.models.DAO.return_dao import ReturnDAO, ReturnLineDAO, ReturnStatus
from app.repositories.product_repository import ProductRepository
from app.utils import throw_conflict_if_found, find_or_throw_not_found
from app.database.database import AsyncSessionLocal
from typing import List, Optional
from datetime import datetime
from app.models.errors.notfound_error import NotFoundError
from app.models.errors.conflict_error import ConflictError
from app.repositories.balance_operation_repository import BalanceOperationRepository



class ReturnRepository:
    def __init__(self, session: Optional[AsyncSession] = None):
        self._session = session

    async def _get_session(self) -> AsyncSession:
        return self._session or AsyncSessionLocal()

    async def create_return(self, sale_id: int) -> ReturnDAO:
        async with await self._get_session() as session:

            stmt = select(SaleDAO).where(SaleDAO.id == sale_id).options(selectinload(SaleDAO.lines))
            result = await session.execute(stmt)
            sale = result.scalar_one_or_none()

            if not sale:
                raise HTTPException(status_code=404, detail="Sale not found")

            new_return = ReturnDAO(
                sale_id=sale.id,
                status=ReturnStatus.OPEN,
                created_at=datetime.utcnow()
            )
            
            for sale_line in sale.lines:
                return_line = ReturnLineDAO(
                    product_barcode=sale_line.product_barcode,
                    quantity=sale_line.quantity,
                    price_per_unit=sale_line.price_per_unit
                )
                new_return.lines.append(return_line)

            session.add(new_return)
            await session.commit()

            final_stmt = (
                select(ReturnDAO)
                .where(ReturnDAO.id == new_return.id)
                .options(selectinload(ReturnDAO.lines))
            )
            result = await session.execute(final_stmt)
            return result.scalar_one()




    async def get_all_returns(self) -> List[ReturnDAO]:
        async with AsyncSessionLocal() as session:
            stmt = select(ReturnDAO).options(selectinload(ReturnDAO.lines))
            result = await session.execute(stmt)
            
            return result.scalars().all()


    async def get_return_by_id(self, return_id: int) -> ReturnDAO:
        async with await self._get_session() as session:
            
            stmt = (select(ReturnDAO).where(ReturnDAO.id == return_id).options(selectinload(ReturnDAO.lines)))
            result = await session.execute(stmt)
            return_record = result.scalar_one_or_none()
            
            if not return_record:
                raise NotFoundError(f"Return with ID '{return_id}' not found")
            return return_record




    async def delete_return(self, return_id: int) -> bool:
        
        async with AsyncSessionLocal() as session:
            stmt = select(ReturnDAO).where(ReturnDAO.id == return_id)
            result = await session.execute(stmt)
            return_record = result.scalar_one_or_none()

            if not return_record:
                raise NotFoundError(f"Return with ID '{return_id}' not found")

            await session.delete(return_record)
            await session.commit()
            return True
        


    async def get_returns_by_sale_id(self, sale_id: int) -> List[ReturnDAO]:
        async with AsyncSessionLocal() as session:

            sale_stmt = select(SaleDAO).where(SaleDAO.id == sale_id)
            sale_result = await session.execute(sale_stmt)
            if not sale_result.scalar_one_or_none():
                raise NotFoundError(f"Sale with ID '{sale_id}' not found")
            
            stmt = (select(ReturnDAO).where(ReturnDAO.sale_id == sale_id).options(selectinload(ReturnDAO.lines)))
            result = await session.execute(stmt)
            return result.scalars().all()
        

    
    async def add_item_to_return(self, return_id: int, barcode: str, amount: int) -> bool:
        async with AsyncSessionLocal() as session:

            if amount <= 0:
                raise ValueError("Returned quantity must be positive.")

            stmt = (
                select(ReturnDAO)
                .where(ReturnDAO.id == return_id)
                .options(selectinload(ReturnDAO.sale).selectinload(SaleDAO.lines))
            )
            result = await session.execute(stmt)
            return_txn = result.scalar_one_or_none()

            if not return_txn:
                raise NotFoundError(f"Return transaction {return_id} not found.")

            sale_line = next((line for line in return_txn.sale.lines if line.product_barcode == barcode), None)
            
            if not sale_line:
                raise ValueError(f"Product with barcode {barcode} was not part of the original sale.")


            if amount > sale_line.quantity:
                raise ValueError(f"Cannot return {amount} units; only {sale_line.quantity} were sold.")

            new_line = ReturnLineDAO(
                return_id=return_id,
                product_barcode=barcode,
                quantity=amount,
                price_per_unit=sale_line.price_per_unit
            )
            
            session.add(new_line)
            await session.commit()
            return True
        


    async def remove_item_from_return(self, return_id: int, barcode: str, amount: int) -> bool:
        async with AsyncSessionLocal() as session:
            if amount <= 0:
                raise ValueError("Amount to remove must be positive.")

            stmt = (
                select(ReturnLineDAO)
                .where(ReturnLineDAO.return_id == return_id)
                .where(ReturnLineDAO.product_barcode == barcode)
            )
            result = await session.execute(stmt)
            return_line = result.scalar_one_or_none()

            if not return_line:
                raise NotFoundError(f"Product {barcode} not found in return transaction {return_id}.")

            if amount > return_line.quantity:
                raise ValueError(f"Cannot reduce {amount} units; there are only {return_line.quantity} in this return.")

            if return_line.quantity > amount:

                return_line.quantity -= amount

            elif return_line.quantity == amount:
                await session.delete(return_line)

            await session.commit()
            return True
        


    async def close_return(self, return_id: int) -> bool:
        async with AsyncSessionLocal() as session:
            stmt = (select(ReturnDAO).where(ReturnDAO.id == return_id).options(selectinload(ReturnDAO.lines)))
            result = await session.execute(stmt)
            return_txn = result.scalar_one_or_none()

            if not return_txn:
                raise NotFoundError(f"Return {return_id} not found")

            if return_txn.status != ReturnStatus.OPEN:
                raise ValueError(f"Return {return_id} is already {return_txn.status}")

            if not return_txn.lines:
                await session.delete(return_txn)
                await session.commit()
                return True

            product_repo = ProductRepository()
            
            for line in return_txn.lines:
                # We need to find the product ID using the barcode
                prod_stmt = select(ProductTypeDAO).where(ProductTypeDAO.product_code == line.product_barcode)
                prod_result = await session.execute(prod_stmt)
                product = prod_result.scalar_one_or_none()
                
                if product:
                    # positive delta increases quantity
                    # Since items are being returned into the store, we use a positive delta
                    await product_repo.update_quantity(product.id, line.quantity)

            return_txn.status = ReturnStatus.CLOSED
            return_txn.closed_at = datetime.utcnow()
            
            await session.commit()
            return True
        


    async def reimburse_return(self, return_id: int) -> bool:
        async with AsyncSessionLocal() as session:
            # 1. Fetch return with lines
            stmt = (select(ReturnDAO).where(ReturnDAO.id == return_id).options(selectinload(ReturnDAO.lines)))
            result = await session.execute(stmt)
            return_txn = result.scalar_one_or_none()

            if not return_txn:
                raise NotFoundError(f"Return {return_id} not found")

            if return_txn.status != ReturnStatus.CLOSED:
                raise ValueError(f"Only CLOSED returns can be reimbursed. Current status: {return_txn.status}")

            total_refund = Decimal("0.0")
            for line in return_txn.lines:
                total_refund += Decimal(str(line.price_per_unit)) * Decimal(str(line.quantity))

            balance_repo = BalanceOperationRepository()
            
            try:
                await balance_repo.create_debit(
                    amount=total_refund,
                    description=f"Refund for Return ID: {return_id}"
                )
            except Exception as e:
                raise ValueError(f"Balance update failed: {str(e)}")

            return_txn.status = ReturnStatus.REIMBURSED
            
            await session.commit()
            return True