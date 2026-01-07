from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.config.logger import get_logger
from app.database.database import engine, init_db
from app.middleware.error_middleware import error_handler
from app.models.errors.app_error import AppError
from app.routes import product_route, order_route, balance_operation_route
from app.routes import user_route, auth_route, sale_route


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_logger(__name__).info("Creating database tables...")
    await init_db()
    yield 
    await engine.dispose()

app = FastAPI(title="EZShop", lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]

    field_name = error.get("loc")[-1]
    error_type = error.get("type")

    # Check if it's an invalid ID (must be positive integer)
    if error_type in ["greater_than", "int_parsing"] and "id" in str(field_name).lower():
        message = "Missing id or invalid id. ID must be a positive integer."
    else:
        message = f"{field_name} is required"

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"message": message},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # should allow all origins for dev purposes
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# register routers
app.include_router(auth_route.router)
app.include_router(user_route.router)
app.include_router(product_route.router)
app.include_router(balance_operation_route.router)
app.include_router(order_route.router)
app.include_router(sale_route.router)

app.add_exception_handler(AppError, error_handler)
app.add_exception_handler(Exception, error_handler)


# simple root
@app.get("/")
def read_root():
    return {"message": "FastAPI MVC Demo"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)