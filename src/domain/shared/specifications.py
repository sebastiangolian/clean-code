from abc import ABC, abstractmethod

from attrs import frozen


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


@frozen
class _AllOf[T](Specification[T]):
    left: Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) and self.right.is_satisfied_by(
            candidate
        )


@frozen
class _AnyOf[T](Specification[T]):
    left: Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) or self.right.is_satisfied_by(
            candidate
        )


@frozen
class _Not[T](Specification[T]):
    spec: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return not self.spec.is_satisfied_by(candidate)
