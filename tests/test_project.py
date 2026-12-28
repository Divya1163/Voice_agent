"""Smoke tests for the initial application package structure."""

from importlib import import_module

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "app.audio",
        "app.services",
        "app.memory",
        "app.turn",
        "app.coach",
        "app.utils",
    ],
)
def test_application_packages_are_importable(module_name: str) -> None:
    """Ensure each planned application package can be imported."""
    import_module(module_name)
