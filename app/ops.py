from collections.abc import Mapping
from typing import Any, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.database import Base

TSqlalchemyModel = TypeVar("TSqlalchemyModel", bound=Base)


class NotUniqueError(ValueError):
    pass


async def create(
    sqlalchemy_model: TSqlalchemyModel,
    data: dict[str, Any],
    session: AsyncSession,
) -> TSqlalchemyModel:
    """ 
    Создаёт объект в базе данных.
    Пример: await create(User, {"email": "a@b.c", "password": "secret"}, session)

    :param model: ORM модель (класс)
    :param data: словарь поле->значение (передаётся в конструктор модели)
    :param session: AsyncSession
    :raises IntegrityError: если данные вызывают конфликт бд
    """

    sqlalchemy_object: TSqlalchemyModel = sqlalchemy_model(**data)
    session.add(sqlalchemy_object)

    try:
        await session.commit()
        return sqlalchemy_object
    
    except IntegrityError as e:
        await session.rollback()
        raise e


async def find_one_by_arg(
    sqlalhemy_model: TSqlalchemyModel, filters: Mapping[str, Any], session: AsyncSession
) -> TSqlalchemyModel | None:
    """
    Найти один объект по набору полей.
    Пример: await find_one_by_arg(User, {"email": "a@b.c"}, session)

    :param model: ORM модель (класс)
    :param filters: словарь поле->значение (передаётся в filter_by)
    :param session: AsyncSession
    :raises NotUniqueError: если найдено более одного объекта
    """

    if not filters:
        raise ValueError("filters must not be empty")

    stmt = select(sqlalhemy_model).filter_by(**filters).limit(2)

    result = await session.execute(stmt)
    items = result.scalars().all()

    if not items:
        return None

    if len(items) > 1:
        raise NotUniqueError(
            f"Expected exactly one {sqlalhemy_model.__name__}, got {len(items)} for {dict(filters)}"
        )

    return items[0]


async def find_many_by_arg(
    sqlalhemy_model: TSqlalchemyModel,
    filter_by: Mapping[str, Any],
    session: AsyncSession,
    batch_size: int | None = None,
) -> list[TSqlalchemyModel]:
    """
    Найти все объекты по набору полей.
    Пример: await find_many_by_arg(User, {"email": "a@b.c"}, session)

    :param model: ORM модель (класс)
    :param filter_by: словарь поле->значение (передаётся в filter_by)
    :param session: AsyncSession
    :param batch_size: размер батча, используется, если значение не None
    """

    if not filter_by:
        raise ValueError("filters must not be empty")

    stmt = select(sqlalhemy_model).filter_by(**filter_by)

    if batch_size is not None:
        stmt = stmt.limit(batch_size)

    result = await session.execute(stmt)
    items = result.scalars().all()

    if not items:
        return []

    return items


