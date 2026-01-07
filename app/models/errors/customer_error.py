from app.models.errors.app_error import AppError


class CustomerCardError(AppError):

    def __init__(self, message: str):
        super().__init__(message, 400)
        self.name = "CustomerCardError"