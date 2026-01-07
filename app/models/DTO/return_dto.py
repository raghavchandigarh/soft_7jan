from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from app.models.DAO.return_dao import ReturnStatus

class ReturnLineDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    return_id: int
    product_barcode: str
    quantity: int
    price_per_unit: float

class ReturnResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sale_id: int
    status: ReturnStatus
    created_at: datetime
    closed_at: Optional[datetime] = None
    lines: List[ReturnLineDTO] = []