from base import Entity, StrictModel
from domain.types import NonEmptyText


class Manufacturer(Entity, StrictModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText

    def _identity(self) -> object:
        return self.manufacturer_id
