from attrs import field, frozen

from domain.shared.validation import non_empty_text


@frozen
class Manufacturer:
    id: str = field(validator=non_empty_text("manufacturer id"))
    name: str = field(validator=non_empty_text("manufacturer name"))
