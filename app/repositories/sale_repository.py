from sqlalchemy import select
from datetime import datetime
from app.database.database import AsyncSessionLocal
from app.models.DAO.sale_dao import SaleDAO, SaleLineDAO
from app.models.sale_status import SaleStatus


class SaleRepository:
    
    async def create_sale(self) -> SaleDAO:
        async with AsyncSessionLocal() as session:
            new_sale = SaleDAO(status=SaleStatus.OPEN, discount_rate=0.0)
            session.add(new_sale)
            await session.commit()
            await session.refresh(new_sale)
            return new_sale

    async def get_sale(self, sale_id: int) -> SaleDAO | None:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            return result.scalars().first()

    async def list_sales(self) -> list[SaleDAO]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO))
            return result.scalars().all()
            
    async def close_sale(self, sale_id: int) -> bool:
        async with AsyncSessionLocal() as session:
            # Eagerly load lines to check if empty
            result = await session.execute(
                select(SaleDAO).where(SaleDAO.id == sale_id).execution_options(populate_existing=True)
            )
            sale = result.scalars().first()
            
            if not sale:
                return False
            
            if sale.status != SaleStatus.OPEN:
                return False
            
            # FR6 Requirement: If the sale is empty, delete it instead of closing it
            if not sale.lines:
                await session.delete(sale)
                await session.commit()
                return True

            sale.status = SaleStatus.PENDING
            sale.closed_at = datetime.utcnow()
            await session.commit()
            return True

    # --- FR6 DB METHODS ---

    async def add_line(self, sale_id: int, barcode: str, quantity: int, price: float) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            if not sale or sale.status != SaleStatus.OPEN:
                return False

            existing_line_query = await session.execute(
                select(SaleLineDAO).where(
                    SaleLineDAO.sale_id == sale_id, 
                    SaleLineDAO.product_barcode == barcode
                )
            )
            existing_line = existing_line_query.scalars().first()

            if existing_line:
                existing_line.quantity += quantity
            else:
                new_line = SaleLineDAO(
                    sale_id=sale_id,
                    product_barcode=barcode,
                    quantity=quantity,
                    price_per_unit=price,
                    discount_rate=0.0
                )
                session.add(new_line)
            
            await session.commit()
            return True

    async def remove_line(self, sale_id: int, barcode: str, quantity: int) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            if not sale or sale.status != SaleStatus.OPEN:
                return False

            line_query = await session.execute(
                select(SaleLineDAO).where(
                    SaleLineDAO.sale_id == sale_id, 
                    SaleLineDAO.product_barcode == barcode
                )
            )
            line = line_query.scalars().first()
            
            if not line:
                return False

            if line.quantity > quantity:
                line.quantity -= quantity
            else:
                await session.delete(line)

            await session.commit()
            return True

    async def update_sale_discount(self, sale_id: int, discount: float) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            if not sale or sale.status != SaleStatus.OPEN:
                return False
            
            sale.discount_rate = discount
            await session.commit()
            return True

    async def update_line_discount(self, sale_id: int, barcode: str, discount: float) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            if not sale or sale.status != SaleStatus.OPEN:
                return False

            line_query = await session.execute(
                select(SaleLineDAO).where(
                    SaleLineDAO.sale_id == sale_id, 
                    SaleLineDAO.product_barcode == barcode
                )
            )
            line = line_query.scalars().first()
            if not line:
                return False
            
            line.discount_rate = discount
            await session.commit()
            return True

    async def update_status(self, sale_id: int, new_status: SaleStatus) -> bool:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            if not sale:
                return False
            
            sale.status = new_status
            await session.commit()
            return True
        
    async def delete_sale(self, sale_id: int) -> int:
        """
        Delete a sale by ID.
        Returns:
            0: Success
            -1: Sale not found
            -2: Invalid State (Cannot delete a PAID sale)
        """
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SaleDAO).where(SaleDAO.id == sale_id))
            sale = result.scalars().first()
            
            if not sale:
                return -1
            
            if sale.status == SaleStatus.PAID:
                return -2
            
            await session.delete(sale)
            await session.commit()
            return 0    