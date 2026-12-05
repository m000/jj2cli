"""Fixtures for all tests."""

from pathlib import Path

import pytest

RESOURCES = Path(__file__).parent / 'resources'


@pytest.fixture
def resources():
    """Path of the shared test inputs and expected outputs."""
    return RESOURCES
