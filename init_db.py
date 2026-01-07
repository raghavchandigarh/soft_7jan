import asyncio
import atexit

from app.database.database import reset_db, init_db as init_database
from app.models.DTO.product_dto import ProductTypeCreateDTO
from app.models.DTO.user_dto import UserDTO
from app.models.user_type import UserType
from app.repositories.balance_operation_repository import BalanceOperationRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.user_repository import UserRepository

TEST_DB_PATH = "data/test_database.sqlite"
TEST_DATABASE_URL = "sqlite+aiosqlite:///data/test_database.sqlite"

async def init_test_db():

    await init_database()

    user_repo = UserRepository()

    admin_dto = UserDTO(username="admin", password="admin123!@#", type=UserType.Administrator)
    manager_dto = UserDTO(username="ShopManager", password="ShManager", type=UserType.ShopManager)
    cashier_dto = UserDTO(username="Cashier", password="Cashier", type=UserType.Cashier)

    # Create users
    await user_repo.create_user(admin_dto.username, admin_dto.password, admin_dto.type)
    await user_repo.create_user(manager_dto.username, manager_dto.password, manager_dto.type)
    await user_repo.create_user(cashier_dto.username, cashier_dto.password, cashier_dto.type)

    print("✅ Test database initialized successfully")

async def clean_test_db():
    await reset_db()
    print("✅ Test database cleaned up successfully")

async def reset():
    await reset_db()
    print("✅ Database reset successfully")
    
if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    loop.run_until_complete(init_test_db())

    # Register cleanup function to run at exit
    atexit.register(lambda: loop.run_until_complete(clean_test_db()))
