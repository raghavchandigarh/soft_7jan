from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Numeric, Enum

from app.database.database import Base
from app.models.balance_operation_type import OperationType


class BalanceOperation(Base):
    __tablename__ = "balance_operations"

    id = Column(Integer, primary_key=True, autoincrement=True)

    type = Column(Enum(OperationType), nullable=False)

    amount = Column(Numeric(10, 2), nullable=False)
    description = Column(String, nullable=True)
    date = Column(DateTime, default=datetime.utcnow, nullable=False)

    __mapper_args__ = {
        "polymorphic_identity": "operation",
        "polymorphic_on": type,
    }


class DebitOperation(BalanceOperation):
    __mapper_args__ = {
        "polymorphic_identity": OperationType.DEBIT,
    }


class CreditOperation(BalanceOperation):
    __mapper_args__ = {
        "polymorphic_identity": OperationType.CREDIT,
    }
