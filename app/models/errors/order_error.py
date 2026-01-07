from app.models.errors.app_error import AppError


class InvalidStatusError(AppError):

    def __init__(self, message: str):
        super().__init__(message, 420)
        self.name = "InvalidOrderStateError"

class PositionMustBeSetError(AppError):

    def __init__(self):
        super().__init__("Position must be set for an order before its arrival", 500)
        self.name = "GeneralError"