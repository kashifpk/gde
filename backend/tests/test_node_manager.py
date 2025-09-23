import pytest
from pydantic import ValidationError

from arango_orm.database import Database
from gde.db.gde_models import CollectionConfig, NodeType
from gde.db.general_models import Node, Link
from gde.schemas import NodeRequestSchema
from gde.utils.node_manager import NodeManager
from gde.db import get_db
from .fixtures import (
    sample_collection_config,  # noqa: F401
    sample_node_type,  # noqa: F401
    sample_node,  # noqa: F401
    collection_without_schema,  # noqa: F401
    sample_non_orm_document,  # noqa: F401
)


def test_node_manager_init_and_default_data_loading(
    sample_node_type: NodeType,  # noqa: F811
    sample_collection_config: CollectionConfig,  # noqa: F811
):
    db: Database = get_db()
    nm = NodeManager(db)
    assert nm is not None
    assert len(nm.collections_map.keys()) > 0
    assert nm.collections_map[NodeType.__collection__].collection_schema == NodeType
    assert len(nm.vertex_collections) > 0
    assert len(nm.edge_collections) > 0


def test_curd_for_item_without_schema(collection_without_schema):  # noqa: F811
    "Add item to a collection for which we don't have any collection config."
    db: Database = get_db()
    nm = NodeManager(db)

    doc_id: str = collection_without_schema.name + "/test"

    # Create
    data = {"_id": doc_id, "foo": "bar", "temp": True}
    r_dict = nm.add_item(NodeRequestSchema(**data))

    assert r_dict["_id"] == data["_id"]
    assert r_dict["foo"] == data["foo"]
    assert r_dict["temp"] is True

    # Retreive
    doc_dict = nm.get_item(doc_id)

    assert isinstance(doc_dict, dict)
    assert doc_dict["_id"] == doc_id
    assert doc_dict["foo"] == "bar"
    assert doc_dict["temp"] is True

    # Update
    doc_dict["foo"] = "bar2"
    doc_dict["abc"] = 123
    del doc_dict["temp"]

    updated_dict = nm.update_item(NodeRequestSchema(**doc_dict))

    assert isinstance(updated_dict, dict)
    assert updated_dict["_id"] == doc_id
    assert updated_dict["foo"] == "bar2"
    assert updated_dict["abc"] == 123
    assert "temp" not in updated_dict

    # Delete
    # Test delete by id
    nm.delete_item(doc_id)
    assert nm.get_item(doc_id) is None

    # Test delete by full document
    r_dict = nm.add_item(NodeRequestSchema(**data))
    nm.delete_item(NodeRequestSchema(**r_dict))
    assert nm.get_item(doc_id) is None


def test_crud_for_node_with_node_type():
    "Add item as Node object with node type set."
    db: Database = get_db()
    nm = NodeManager(db)
    doc_id = Node.__collection__ + "/test-node"

    data = {"_id": doc_id, "foo": "bar", "temp": True}
    r_dict = nm.add_item(NodeRequestSchema(**data))

    assert r_dict["_id"] == data["_id"]
    assert r_dict["foo"] == data["foo"]
    assert r_dict["node_type"] is None
    assert r_dict["temp"] is True

    # Retreive
    doc_dict = nm.get_item(doc_id)

    assert isinstance(doc_dict, dict)
    assert doc_dict["_id"] == doc_id
    assert doc_dict["foo"] == "bar"
    assert doc_dict["node_type"] is None
    assert doc_dict["temp"] is True

    # Update
    doc_dict["foo"] = "bar2"
    doc_dict["abc"] = 123
    del doc_dict["temp"]

    updated_dict = nm.update_item(NodeRequestSchema(**doc_dict))

    assert isinstance(updated_dict, dict)
    assert updated_dict["_id"] == doc_id
    assert updated_dict["foo"] == "bar2"
    assert updated_dict["abc"] == 123
    assert updated_dict["node_type"] is None
    assert "temp" not in updated_dict

    # Delete
    # Test delete by id
    nm.delete_item(doc_id)
    assert nm.get_item(doc_id) is None

    # Test delete by full document
    r_dict = nm.add_item(NodeRequestSchema(**data))
    nm.delete_item(NodeRequestSchema(**r_dict))
    assert nm.get_item(doc_id) is None


def test_crud_for_node_with_collection_config_schema(sample_collection_config: CollectionConfig):  # noqa: F811
    "Add item to a collection for which we have collection config."
    db: Database = get_db()
    nm = NodeManager(db)
    doc_id = NodeType.__collection__ + "/person"

    data = {
        "_id": doc_id,
        "_key": "person",
        "fields": [
            {"name": "name", "label": "Person name", "data_type": "string"},
            {
                "name": "gender",
                "label": "Gender",
                "data_type": "string",
                "choices": ["male", "female"],
            },
        ],
    }

    r_dict = nm.add_item(NodeRequestSchema(**data))

    assert r_dict["_id"] == doc_id
    assert r_dict["_key"] == "person"
    assert len(r_dict["fields"]) == 2

    assert r_dict["fields"][0]["name"] == "name"
    assert r_dict["fields"][0]["label"] == "Person name"
    assert r_dict["fields"][0]["data_type"] == "string"

    assert r_dict["fields"][1]["name"] == "gender"
    assert r_dict["fields"][1]["label"] == "Gender"
    assert r_dict["fields"][1]["data_type"] == "string"
    assert r_dict["fields"][1]["choices"] == ["male", "female"]

    # Retreive
    doc_dict = nm.get_item(doc_id)

    assert isinstance(doc_dict, dict)
    assert doc_dict["_id"] == doc_id
    assert doc_dict["_key"] == "person"

    assert len(r_dict["fields"]) == 2
    assert r_dict["fields"][0]["name"] == "name"
    assert r_dict["fields"][0]["label"] == "Person name"
    assert r_dict["fields"][0]["data_type"] == "string"

    assert r_dict["fields"][1]["name"] == "gender"
    assert r_dict["fields"][1]["label"] == "Gender"
    assert r_dict["fields"][1]["data_type"] == "string"
    assert r_dict["fields"][1]["choices"] == ["male", "female"]

    # Update
    doc_dict["fields"] = [
            {"name": "temp", "label": "Temp name", "data_type": "string"},
        ]

    updated_dict = nm.update_item(NodeRequestSchema(**doc_dict))

    assert isinstance(updated_dict, dict)
    assert updated_dict["_id"] == doc_id
    assert updated_dict["_key"] == "person"

    assert len(updated_dict["fields"]) == 1
    assert updated_dict["fields"][0]["name"] == "temp"
    assert updated_dict["fields"][0]["label"] == "Temp name"
    assert updated_dict["fields"][0]["data_type"] == "string"

    # Delete
    # Test delete by id
    nm.delete_item(doc_id)
    assert nm.get_item(doc_id) is None

    # Test delete by full document
    r_dict = nm.add_item(NodeRequestSchema(**data))
    nm.delete_item(NodeRequestSchema(**r_dict))
    assert nm.get_item(doc_id) is None


def test_add_node_with_schema_validation_failure(sample_collection_config: CollectionConfig):  # noqa: F811
    "Assert that adding item to a collection with collection config fails if schema is not validated."
    db: Database = get_db()
    nm = NodeManager(db)

    # missing name for fields
    data = {
        "_id": NodeType.__collection__ + "/person",
        "_key": "person",
        "fields": [
            {"label": "Person name", "data_type": "string"},
            {"data_type": "string", "choices": ["male", "female"]},
        ],
    }

    # assert that following line raises validationerror
    with pytest.raises(ValidationError):
        _ = nm.add_item(NodeRequestSchema(**data))


def test_get_item_for_node_object(sample_node: Node):  # noqa: F811
    db: Database = get_db()
    nm: NodeManager = NodeManager(db)

    doc_dict = nm.get_item(sample_node.id_)

    assert isinstance(doc_dict, dict)
    assert doc_dict["_id"] == sample_node.id_
    assert doc_dict["_key"] == sample_node.key_
    assert doc_dict["usage"] == sample_node.usage
    assert doc_dict["node_type"] is None


def test_get_item_for_item_with_collection_config_present(
    sample_node_type: NodeType,  # noqa: F811
    sample_collection_config: CollectionConfig,  # noqa: F811
):
    db: Database = get_db()
    nm: NodeManager = NodeManager(db)

    doc_dict = nm.get_item(sample_node_type.id_)

    assert isinstance(doc_dict, dict)
    assert doc_dict["_id"] == sample_node_type.id_
    assert doc_dict["_key"] == sample_node_type.key_
    assert doc_dict["label_field"] == sample_node_type.label_field
    assert doc_dict["default_display_type"] == sample_node_type.default_display_type
    assert doc_dict["default_display_value"] == sample_node_type.default_display_value


def test_deleting_node_deletes_dangling_edges(sample_node: Node):  # noqa: F811
    # Create another node and link it with sample node
    db: Database = get_db()

    n2 = Node(_key='node2')
    db.add(n2)
    l1 = Link(_from=sample_node.id_, _to=n2.id_)
    db.add(l1)

    assert db.exists(sample_node)
    assert db.exists(n2)
    assert db.exists(l1)

    nm: NodeManager = NodeManager(db)
    nm.delete_item(n2.id_)

    assert db.exists(sample_node)
    assert not db.exists(n2)
    assert not db.exists(l1)
