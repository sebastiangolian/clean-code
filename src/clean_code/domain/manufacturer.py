from clean_code.base import DomainModel, Entity
from clean_code.domain.types import NonEmptyText


class Manufacturer(Entity, DomainModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText

    def _identity(self) -> object:
        return self.manufacturer_id
