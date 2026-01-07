from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.database import Base
from sqlalchemy.orm import relationship


class CustomerDAO(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)

    # link to loyalty-card
    loyalty_card = relationship("LoyaltyCardDAO", back_populates="customer", uselist=False)



class LoyaltyCardDAO(Base):
    __tablename__ = "loyalty_cards"
    id = Column(Integer, primary_key=True, autoincrement=True)
    points = Column(Integer, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), unique=True)

    #link to customer
    customer = relationship("CustomerDAO", back_populates="loyalty_card")

