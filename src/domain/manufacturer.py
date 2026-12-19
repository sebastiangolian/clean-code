from base import StrictModel
from domain.types import NonEmptyText


class Manufacturer(StrictModel):
    id: NonEmptyText
    name: NonEmptyText
