from typing import TYPE_CHECKING

from clean_code.base import DomainModel
from clean_code.domain.types import NonEmptyText


class Manufacturer(DomainModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText

    if TYPE_CHECKING:

        def __init__(
            self, manufacturer_id: NonEmptyText, name: NonEmptyText
        ) -> None: ...

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Manufacturer):
            return False
        return self.manufacturer_id == other.manufacturer_id

    def __hash__(self) -> int:
        return hash(self.manufacturer_id)
