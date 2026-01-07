from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.DAO.customer_dao import CustomerDAO, LoyaltyCardDAO
from app.models.DTO.customer_dto import LoyaltyCardDTO
from app.models.errors.customer_error import CustomerCardError
from app.utils import find_or_throw_not_found
from app.database.database import AsyncSessionLocal
from typing import Optional


class CustomerRepository:

    def __init__(self, session: Optional[AsyncSession] = None):
        self._session = session

    async def _get_session(self) -> AsyncSession:
        return self._session or AsyncSessionLocal()

    async def create_customer(self, name: str, card: LoyaltyCardDTO = None) -> CustomerDAO:
        """
        Create customer
        """
        async with await self._get_session() as session:
            customer = CustomerDAO(name=name)
            session.add(customer)
            await session.refresh(customer)
            if card:
                loyalty_card = LoyaltyCardDAO(points=card.points, customer_id=customer.id)
                session.add(loyalty_card)
            await session.commit()
            return customer

    async def create_loyalty_card(self) -> LoyaltyCardDAO:
        """
        Create loyalty card
        """
        async with await self._get_session() as session:
            card = LoyaltyCardDAO(points=0)
            session.add(card)
            await session.commit()
            await session.refresh(card)
            return card

    async def get_customer(self, customer_id: int) -> CustomerDAO:
        """
        Get customer by id or throw NotFoundError if not found
        """
        async with await self._get_session() as session:
            customer = await session.get(CustomerDAO, customer_id)
            return find_or_throw_not_found(
                [customer] if customer else [],
                lambda _: True,
                f"Customer with id '{customer_id}' not found"
            )

    async def list_customers(self) -> list[CustomerDAO]:
        """Get all customers"""
        async with await self._get_session() as session:
            result = await session.execute(select(CustomerDAO))
            return result.scalars().all()

    async def update_customer(self, customer_id: int, name: str = None, card: LoyaltyCardDTO|dict = None) -> CustomerDAO:
        """
        Update customer information. Throw NotFoundError if not found
        """
        async with await self._get_session() as session:
            customer = await session.get(CustomerDAO, customer_id)
            find_or_throw_not_found(
                [customer] if customer else [],
                lambda _: True,
                f"Customer with id '{customer_id}' not found"
            )
            if name:
                customer.name = name

            if card == {}:
                past_loyalty_card = customer.loyalty_card
                await session.delete(past_loyalty_card)
                customer.loyalty_card = None
            elif card is not None and isinstance(card, LoyaltyCardDTO):
                loyalty_card = await session.get(LoyaltyCardDAO, card.loyalty_card)
                find_or_throw_not_found(
                    [loyalty_card] if loyalty_card else [],
                    lambda _: True,
                    f"Loyalty card with id '{card.id}' not found"
                )
                loyalty_card.customer_id = customer.id

            await session.commit()
            await session.refresh(customer)
            return customer

    async def delete_customer(self, customer_id: int) -> bool:
        """
        Delete customer by id. Will throw NotFoundError if customer doesn't exist
        """
        async with await self._get_session() as session:
            customer = await session.get(CustomerDAO, customer_id)

            find_or_throw_not_found(
                [customer] if customer else [],
                lambda _: True,
                f"Customer with id '{customer_id}' not found"
            )

            await session.delete(customer)
            await session.commit()
            return True

    async def attach_loyalty_card_to_customer(self, customer_id: int, card_id: int) -> CustomerDAO:
        """
        Attach existing card to a customer
        """
        async with await self._get_session() as session:
            card = await session.get(LoyaltyCardDAO, card_id)
            find_or_throw_not_found(
                [card] if card else [],
                lambda _: True,
                f"Loyalty card with id '{card_id}' not found"
            )

            customer = await session.get(CustomerDAO, customer_id)
            find_or_throw_not_found(
                [customer] if customer else [],
                lambda _: True,
                f"Customer with id '{customer_id}' not found"
            )

            card.customer_id = customer_id
            await session.commit()
            await session.refresh(card)
            await session.refresh(customer)
            return customer

    async def modify_loyalty_card_points(self, card_id: int, points: int) -> LoyaltyCardDAO:
        async with await self._get_session() as session:
            card = await session.get(LoyaltyCardDAO, card_id)
            find_or_throw_not_found(
                [card] if card else [],
                lambda _: True,
                f"Loyalty card with id '{card_id}' not found"
            )
            if points < 0:
                if card.points<abs(points):
                    raise CustomerCardError("Insufficient points on the card")
            card.points += points
            await session.commit()
            await session.refresh(card)
            return card


