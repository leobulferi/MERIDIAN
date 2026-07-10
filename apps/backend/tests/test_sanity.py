"""Sanity test verifying the backend package and test tooling are wired up correctly."""

from meridian_backend import __version__


def test_package_importable() -> None:
    assert __version__ == "0.1.0"


def test_arithmetic_sanity() -> None:
    assert 1 + 1 == 2
