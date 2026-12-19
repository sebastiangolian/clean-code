from base import StrictModel
from domain.types import NonEmptyText


class Manufacturer(StrictModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText
