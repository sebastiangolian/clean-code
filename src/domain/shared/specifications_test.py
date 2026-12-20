from dataclasses import dataclass

import pytest

from domain.shared import Specification


@dataclass(frozen=True)
class AtLeast(Specification[int]):
    minimum: int

    def is_satisfied_by(self, candidate: int) -> bool:
        return candidate >= self.minimum


@dataclass(frozen=True)
class Even(Specification[int]):
    def is_satisfied_by(self, candidate: int) -> bool:
        return candidate % 2 == 0


@pytest.mark.parametrize(
    ("spec", "candidate", "expected"),
    [
        (AtLeast(10), 10, True),
        (AtLeast(10), 9, False),
        (AtLeast(10) & Even(), 12, True),
        (AtLeast(10) & Even(), 11, False),
        (AtLeast(10) | Even(), 4, True),
        (AtLeast(10) | Even(), 3, False),
        (~Even(), 3, True),
        (AtLeast(10) & ~Even(), 11, True),
    ],
)
def test_specifications_combine(
    spec: Specification[int], candidate: int, expected: bool
) -> None:
    assert spec.is_satisfied_by(candidate) is expected
