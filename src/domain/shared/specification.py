from abc import ABC, abstractmethod
from dataclasses import dataclass


class Specification[T](ABC):
    __slots__ = ()

    @abstractmethod
    def is_satisfied_by(self, candidate: T) -> bool: ...

    def __and__(self, other: Specification[T]) -> Specification[T]:
        return _AllOf(self, other)

    def __or__(self, other: Specification[T]) -> Specification[T]:
        return _AnyOf(self, other)

    def __invert__(self) -> Specification[T]:
        return _Not(self)


@dataclass(frozen=True, slots=True)
class _AllOf[T](Specification[T]):
    left: Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) and self.right.is_satisfied_by(
            candidate
        )


@dataclass(frozen=True, slots=True)
class _AnyOf[T](Specification[T]):
    left: Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) or self.right.is_satisfied_by(
            candidate
        )


@dataclass(frozen=True, slots=True)
class _Not[T](Specification[T]):
    spec: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return not self.spec.is_satisfied_by(candidate)
