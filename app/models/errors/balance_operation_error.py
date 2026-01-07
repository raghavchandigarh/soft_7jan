from app.models.errors.app_error import AppError


class InsufficientBalanceError(AppError):

    def __init__(self):
        super().__init__("Insufficient balance for the operation", 421)
        self.name = "BalanceError"