from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional
import re

class ProductTypeDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int = Field(..., description="The unique identifier of the product type")
    product_code: str = Field(..., alias="productCode", serialization_alias="productCode", description="The product code (barcode) of the product type")
    description: str = Field(..., description="The description of the product type")
    price_per_unit: float = Field(..., gt=0, alias="pricePerUnit", serialization_alias="pricePerUnit", description="The price per unit of the product type")
    note: Optional[str] = Field(None, description="Additional note for the product type")
    quantity: int = Field(default=0, ge=0, description="Available quantity of the product")
    position: Optional[str] = Field(None, description="Shelf position in format aisle-shelf-level")

class ProductTypeCreateDTO(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    product_code: str = Field(..., alias="productCode", description="The product code (barcode) must be 12-14 digits")
    description: str = Field(..., min_length=1, description="The description of the product type")
    price_per_unit: float = Field(..., gt=0, alias="pricePerUnit", description="The price per unit of the product type")
    note: Optional[str] = Field(None, description="Additional note for the product type")
    quantity: int = Field(default=0, ge=0, description="Available quantity of the product (default: 0)")
    position: Optional[str] = Field(None, description="Shelf position in format <digits>-<letters>-<digits>")
    
    @field_validator('product_code')
    @classmethod
    def validate_barcode(cls, v: str) -> str:
        """Validate that barcode is a string of 12-14 digits as per swagger spec"""
        if not re.match(r'^\d{12,14}$', v):
            raise ValueError('barcode must be a string of 12-14 digits')
        return v
    
    @field_validator('position')
    @classmethod
    def validate_position(cls, v: Optional[str]) -> Optional[str]:
        """Validate that position matches format <digits>-<letters>-<digits>"""
        if v is not None and v != '' and not re.match(r'^\d+-[A-Za-z]+-\d+$', v):
            raise ValueError('position must match format <digits>-<letters>-<digits> (e.g., "2-B-1")')
        return v if v != '' else None

class ProductTypeUpdateDTO(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    
    description: Optional[str] = Field(None, description="The new description of the product type")
    product_code: str = Field(..., alias="productCode", description="The new barcode (12-14 digits)")
    price_per_unit: Optional[float] = Field(None, gt=0, alias="pricePerUnit", description="The new price per unit of the product type")
    note: Optional[str] = Field(None, description="The new note for the product type")
    
    @field_validator('product_code')
    @classmethod
    def validate_barcode(cls, v: str) -> str:
        """Validate that barcode is a string of 12-14 digits as per swagger spec"""
        if not re.match(r'^\d{12,14}$', v):
            raise ValueError('barcode must be a string of 12-14 digits')
        return v

class BooleanResponseDTO(BaseModel):
    """Response DTO for operations that return a boolean success status"""
    success: bool = Field(..., description="Whether the operation was successful")
