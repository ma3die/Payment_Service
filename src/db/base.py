import uuid
from datetime import datetime
from typing import Type, TypeVar

from sqlalchemy import DateTime, MetaData
from sqlalchemy import func, UUID, String
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped, mapped_column

from config import DB_NAMING_CONVENTION, ModelIDType, settings
from pydantic import BaseModel as BaseSchema

MAX_RECURSION_LEVEL = settings.db.MAX_RECURSION_LEVEL

T = TypeVar("T", bound="AbsBase")


class AbsBase(DeclarativeBase):
    __abstract__ = True
    metadata = MetaData(naming_convention=DB_NAMING_CONVENTION)
    max_levels = MAX_RECURSION_LEVEL

    def to_dict(self, lvl=0, max_levels=None) -> dict:
        if max_levels is None:
            max_levels = self.max_levels

        if lvl >= max_levels:
            return {}

        parsed_schema: dict = dict()
        for key, value in self.__dict__.items():
            if key.startswith("_"):
                continue
            elif isinstance(value, list):
                new_value_list = list()
                for value_element in value:
                    new_value_list.append(value_element.to_dict(lvl + 1, max_levels))
                if new_value_list:
                    value = new_value_list

            elif isinstance(value, BaseSchema):
                value = value.to_dict(lvl + 1, max_levels)
            parsed_schema.update({key: value})
        return parsed_schema

    def to_schema(self, schema: Type[T], max_levels=None) -> T:
        return schema(**self.to_dict(max_levels=max_levels))

    @classmethod
    def from_dict(cls: Type[T], data: dict) -> T:
        valid_data: dict = {
            key: value for key, value in data.items() if key in cls.__dict__
        }
        return cls(**valid_data)

    @classmethod
    def from_schema(cls: Type[T], data: BaseSchema) -> T:
        return cls.from_dict(data.model_dump())

    def __repr__(self) -> str:
        return str(self.to_dict())


class BaseModel(AbsBase):
    __abstract__ = True

    id: Mapped[ModelIDType] = mapped_column(
        UUID,
        primary_key=True,
        index=True,
        default=uuid.uuid4,
        comment="Identifier",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        nullable=False,
        comment="Creation timestamp",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Last update timestamp",
    )


class BaseIdempotencyKeyModel(AbsBase):
    __abstract__ = True

    key: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        index=True,
        comment="Уникальный idempotency ключ.")
