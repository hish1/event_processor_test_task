from pydantic import BaseModel


class BaseService:
    """Kласс для реализации логики."""

    model = None

    @classmethod
    def get_objects(self) -> BaseModel:
        """Логика получения нескольких сущностей."""
        ...

    def get_object(self) -> BaseModel:
        """Логика получения одной сущности."""
        ...

    @classmethod
    def create_object(self) -> BaseModel:
        """Логика создания сущности."""
        ...

