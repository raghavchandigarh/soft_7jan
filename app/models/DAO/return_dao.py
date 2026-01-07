from sqlalchemy import Column, Integer, String, ForeignKey, Enum, DateTime, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum as PyEnum
from app.database.database import Base
# from app.models.DAO.order_dao import OrderDAO
from app.models.DAO.product_dao import ProductTypeDAO
from app.models.DAO.sale_dao import SaleDAO



class ReturnStatus(PyEnum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    REIMBURSED = "REIMBURSED"

class ReturnDAO(Base):
    __tablename__ = "returns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sale_id = Column(Integer, ForeignKey('sales.id'), nullable=False)
    status = Column(Enum(ReturnStatus), default=ReturnStatus.OPEN)
    created_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sale = relationship("SaleDAO", backref="returns")

    lines = relationship("ReturnLineDAO", back_populates="return_")



class ReturnLineDAO(Base):
    __tablename__ = "return_lines"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    return_id = Column(Integer, ForeignKey('returns.id'), nullable=False)
    product_barcode = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    price_per_unit = Column(Numeric(10, 2), nullable=False)

    return_ = relationship("ReturnDAO", back_populates="lines")
