from dataclasses import dataclass

from domain.shared.validation import require_text


@dataclass(frozen=True, slots=True)
class Manufacturer:
    id: str
    name: str

    def __post_init__(self) -> None:
        require_text(self.id, "manufacturer id")
        require_text(self.name, "manufacturer name")
