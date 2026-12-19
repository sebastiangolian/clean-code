"""Unit tests for the public greeting API."""

import pytest

from clean_code import create_greeting


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Ada", "Hello, Ada!"),
        ("Grace Hopper", "Hello, Grace Hopper!"),
        ("  Linus  ", "Hello, Linus!"),
        ("Łukasz", "Hello, Łukasz!"),
    ],
)
def test_create_greeting_returns_normalized_greeting(
    name: str, expected: str
) -> None:
    assert create_greeting(name) == expected


@pytest.mark.parametrize("name", ["", " ", "\t", "\n  "])
def test_create_greeting_rejects_empty_or_whitespace_name(name: str) -> None:
    with pytest.raises(ValueError, match="name must not be empty"):
        create_greeting(name)
