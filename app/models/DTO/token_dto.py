from pydantic import BaseModel


class TokenDTO(BaseModel):
    token: str

class BooleanResponse(BaseModel):
    success: bool