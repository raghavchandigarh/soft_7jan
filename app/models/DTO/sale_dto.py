from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.models.sale_status import SaleStatus

class SaleLineDTO(BaseModel):
    product_barcode: str
    quantity: int
    price_per_unit: float
    discount_rate: float
    total_price: Optional[float] = 0.0

class SaleDTO(BaseModel):
    id: int
    created_at: datetime
    closed_at: Optional[datetime] = None
    discount_rate: float
    status: SaleStatus
    lines: List[SaleLineDTO] = []
    
    class Config:
        from_attributes = True