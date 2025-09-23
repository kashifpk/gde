from typing import Any, Generator
from arango_orm.database import Database
import pytest
from pydantic import BaseModel, Field
from arango_orm import Collection, Relation

from gde.db import get_db
from gde.db.gde_models import CollectionConfig, NodeType
from gde.db.general_models import GeneralGraph, Node, Link


@pytest.fixture
def sample_node_type() -> Generator[NodeType, Any, None]:
    db: Database = get_db()
    node_type = NodeType(
        _key="test_node_type",
        label_field="name",
        default_display_type="color",
        default_display_value="red",
        is_edge=False,
        allows_extra_fields=False,
    )
    db.add(node_type)

    yield node_type

    db.delete(node_type)


@pytest.fixture
def sample_collection_config() -> Generator[CollectionConfig, Any, None]:
    db: Database = get_db()
    collection_config = CollectionConfig(
        _key=NodeType.__collection__,
        default_display_type="color",
        default_display_value="green",
        is_edge=False,
        allows_extra_fields=False,
        fields_schema="gde.db.gde_models.NodeType",
    )
    db.add(collection_config)

    yield collection_config

    db.delete(collection_config)


@pytest.fixture
def sample_node() -> Generator[Node, Any, None]:
    db: Database = get_db()
    node = Node(_key="sample_node", name="sample_node", usage="for testing")
    db.add(node)

    yield node

    db.delete(node)


@pytest.fixture
def collection_without_schema():
    "Creates a collection in the DB without any mode or schema associated with it."
    db: Database = get_db()

    col = db._db.create_collection(
        name="non_orm_collection",
    )

    yield col

    db._db.delete_collection(col.name)


@pytest.fixture
def sample_non_orm_document(collection_without_schema):# -> Generator[Any | dict, Any, None]:# -> Generator[Any | dict, Any, None]:# -> Generator[Any | dict, Any, None]:# -> Generator[Any | dict, Any, None]:
    db: Database = get_db()

    data = {"_id": collection_without_schema.name + "/non-orm-doc", "foo": "bar"}
    doc_meta:dict = db._db.insert_document(collection_without_schema.name, data)

    yield doc_meta

    db._db.delete_document(doc_meta["_id"])
