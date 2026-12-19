from typing import Annotated

from pydantic import Field, StrictStr

from clean_code.base import DomainModel

NonEmptyText = Annotated[StrictStr, Field(min_length=1)]


class Manufacturer(DomainModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Manufacturer):
            return NotImplemented
        return self.manufacturer_id == other.manufacturer_id

    def __hash__(self) -> int:
        return hash(self.manufacturer_id)
