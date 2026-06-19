from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.settings import settings as s

engine = create_async_engine(
    s.get_db_url(),
    future=True,
)

async_session_maker = async_sessionmaker(engine, autoflush=False, expire_on_commit=False)


async def get_db_session() -> AsyncGenerator:
    """
    Функция, возвращающая асинхронную сессия с бд.

    Yields:
        Iterator[AsyncGenerator]: асинхронную сессия с бд.
    """

    async with async_session_maker() as session:
        yield session


class Base(DeclarativeBase):
    """Базовый клас для таблиц"""
