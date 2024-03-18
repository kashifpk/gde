import os

import pytest

from gde.db import get_db
from gde.db.models import GeneralGraph, Setting, UserGraph, NodeType

@pytest.fixture(scope="session", autouse=True)
def tests_init():
    """This only gets executed once."""

    print("tests_init fixture called.")
    old_environment = os.environ.get("ENVIRONMENT", None)
    os.environ["ENVIRONMENT"] = "testing"

    db = get_db()

    # deliberately not dropping after `yield` so after tests run the tables and
    # data from last test run remains in test db for inspection
    db.create_all([GeneralGraph, Setting, UserGraph, NodeType])
    print("Graphs and collections created!")

    yield None

    if old_environment is None:
        del os.environ["ENVIRONMENT"]
    else:
        os.environ["ENVIRONMENT"] = old_environment