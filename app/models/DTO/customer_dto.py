from pydantic import BaseModel, Field
from typing import Optional
from app.models.user_type import UserType

class LoyaltyCardDTO(BaseModel):
    id: Optional[int] = None
    points: int = Field()

class CustomerDTO(BaseModel):
    id: Optional[int] = None
    name: str = Field(min_length=2)
    type: Optional[UserType] = None
    card: LoyaltyCardDTO|dict