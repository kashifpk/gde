import os

import pytest

from gde.db import get_db
from gde.db.gde_models import Setting, UserGraph, NodeType, CollectionConfig
from gde.db.general_models import GeneralGraph


@pytest.fixture(scope="session", autouse=True)
def tests_init():
    """This only gets executed once."""

    print("tests_init fixture called.")
    assert os.environ.get("ENVIRONMENT", None) == "testing"

    db = get_db()

    db.drop_all([Setting, UserGraph, NodeType, CollectionConfig, GeneralGraph])
    # deliberately not dropping after `yield` so after tests run the tables and
    # data from last test run remains in test db for inspection
    db.create_all([Setting, UserGraph, NodeType, CollectionConfig, GeneralGraph])
    print("Graphs and collections created!")

    yield None
