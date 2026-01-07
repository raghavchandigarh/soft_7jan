from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator
from typing import Optional

from app.models.order_status import OrderStatus


class OrderDTO(BaseModel):
    id: Optional[int] = None
    quantity: int
    product_barcode: str
    price_per_unit: float
    status: Optional[OrderStatus]
    issue_date: datetime

class OrderCreateRequestDTO(BaseModel):
    quantity: int
    product_barcode: str
    price_per_unit: float
    issue_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator('quantity')
    @classmethod
    def validate_quantity(cls, v):
        if v <= 0:
            raise ValueError('quantity must be greater than 0')
        return v

    @field_validator('price_per_unit')
    @classmethod
    def validate_price(cls, v):
        if v <= 0:
            raise ValueError('price_per_unit must be greater than 0')
        return v