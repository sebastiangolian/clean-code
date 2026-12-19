"""Small greeting use case used as the application skeleton example."""


def create_greeting(name: str) -> str:
    """Return a greeting for a non-empty name.

    Args:
        name: Person's name. Leading and trailing whitespace is ignored.

    Raises:
        ValueError: If the name is empty or contains only whitespace.
    """
    normalized_name = name.strip()
    if not normalized_name:
        raise ValueError("name must not be empty")

    return f"Hello, {normalized_name}!"
