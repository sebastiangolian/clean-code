"""Manufacturer entity and its domain invariants."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Manufacturer:
    """A manufacturer identified by a stable, non-empty identifier.

    The identifier and name are normalized by trimming surrounding whitespace.
    A manufacturer is immutable after construction so its identity and descriptive
    data cannot be changed behind the back of products that reference it.
    """

    manufacturer_id: str
    name: str

    def __post_init__(self) -> None:
        """Validate and normalize manufacturer identity and name."""
        if not isinstance(self.manufacturer_id, str):
            raise TypeError("manufacturer_id must be a string")
        if not isinstance(self.name, str):
            raise TypeError("name must be a string")

        manufacturer_id = self.manufacturer_id.strip()
        name = self.name.strip()

        if not manufacturer_id:
            raise ValueError("manufacturer_id must not be empty")
        if not name:
            raise ValueError("name must not be empty")

        object.__setattr__(self, "manufacturer_id", manufacturer_id)
        object.__setattr__(self, "name", name)
