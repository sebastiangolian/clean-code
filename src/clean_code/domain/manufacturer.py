from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)


class Manufacturer:

    manufacturer_id: str
    name: str = field(compare=False)

    def __post_init__(self) -> None:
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
