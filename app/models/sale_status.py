from enum import Enum

class SaleStatus(str, Enum):
    OPEN = "OPEN"
    PENDING = "PENDING"  # Closed but not paid
    PAID = "PAID"