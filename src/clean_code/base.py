from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    def __init__(self, *args: object, **data: object) -> None:
        fields = tuple(type(self).model_fields)
        if len(args) > len(fields):
            raise TypeError(
                f"Expected at most {len(fields)} positional arguments, got {len(args)}"
            )

        for field_name, value in zip(fields, args, strict=False):
            if field_name in data:
                raise TypeError(f"Multiple values for field {field_name!r}")
            data[field_name] = value

        super().__init__(**data)


class MutableDomainModel(DomainModel):
    model_config = ConfigDict(frozen=False)
