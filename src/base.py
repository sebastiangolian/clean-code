from abc import ABC, abstractmethod

from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class MutableDomainModel(DomainModel):
    model_config = ConfigDict(frozen=False)


class Entity(ABC):
    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        mro = cls.__mro__
        if BaseModel in mro and mro.index(BaseModel) < mro.index(Entity):
            raise TypeError(f"{cls.__name__} must list Entity before its model base")

    @abstractmethod
    def _identity(self) -> object: ...

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity) or type(other) is not type(self):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        return hash((type(self), self._identity()))
