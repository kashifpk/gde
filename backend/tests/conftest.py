import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def tests_init():
    """This only gets executed once."""

    print("tests_init fixture called.")
    assert os.environ.get("ENVIRONMENT", None) == "testing"

    yield None
