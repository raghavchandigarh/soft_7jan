from sqlalchemy import Column, Integer, String, Float
from app.database.database import Base

class ProductTypeDAO(Base):
    __tablename__ = 'product_types'

    id = Column(Integer, primary_key=True, index=True)
    product_code = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=False)
    price_per_unit = Column(Float, nullable=False)
    note = Column(String, nullable=True)
    quantity = Column(Integer, nullable=False, default=0)
    position = Column(String, nullable=True)
