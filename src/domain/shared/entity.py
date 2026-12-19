from abc import ABC, abstractmethod


class Entity(ABC):
    __slots__ = ()

    @abstractmethod
    def _identity(self) -> object: ...

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity) or type(other) is not type(self):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        return hash((type(self), self._identity()))
