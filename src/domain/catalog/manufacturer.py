from base import StrictModel
from domain.shared.types import NonEmptyText


class Manufacturer(StrictModel):
    id: NonEmptyText
    name: NonEmptyText
