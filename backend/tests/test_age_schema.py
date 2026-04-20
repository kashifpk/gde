"""Tests for AGE adapter's schema-JSON path (loader, validators, structure projection)."""

import json

import pytest

from gde.adapters._age_common import (
    GraphSchema,
    SchemaDocumentError,
    _load_schema,
    _schema_to_fields,
    _validate_partial_record,
    _validate_record,
)
from gde.adapters.age import AGEAdapter


@pytest.fixture
def person_schema_doc() -> dict:
    return {
        "graphName": "social",
        "exportedAt": "2026-04-20T10:00:00Z",
        "exporterVersion": "age-orm 0.2.0",
        "vertices": {
            "Person": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "age": {"type": "integer", "minimum": 0, "maximum": 150},
                    "role": {"type": "string", "enum": ["admin", "user", "guest"]},
                    "email": {"type": "string", "format": "email"},
                },
            },
        },
        "edges": {
            "KNOWS": {
                "type": "object",
                "from": "Person",
                "to": "Person",
                "properties": {"since": {"type": "string", "format": "date"}},
            },
        },
        "relationships": [
            {
                "from": "Person",
                "via": "KNOWS",
                "to": "Person",
                "name": "friends",
                "cardinality": "many",
            },
        ],
    }


@pytest.fixture
def person_schema(person_schema_doc: dict) -> GraphSchema:
    return _load_schema(person_schema_doc)


# -- _load_schema --


def test_load_schema_from_dict(person_schema_doc: dict) -> None:
    schema = _load_schema(person_schema_doc)
    assert isinstance(schema, GraphSchema)
    assert schema.graph_name == "social"
    assert schema.exported_at == "2026-04-20T10:00:00Z"
    assert "Person" in schema.vertices
    assert "KNOWS" in schema.edges
    assert schema.edges["KNOWS"].from_label == "Person"
    assert schema.edges["KNOWS"].to_label == "Person"
    assert len(schema.relationships) == 1
    assert schema.relationships[0].name == "friends"


def test_load_schema_from_path(tmp_path, person_schema_doc: dict) -> None:
    p = tmp_path / "schema.json"
    p.write_text(json.dumps(person_schema_doc))
    schema = _load_schema(str(p))
    assert schema.graph_name == "social"


def test_load_schema_missing_file(tmp_path) -> None:
    with pytest.raises(SchemaDocumentError, match="not found"):
        _load_schema(str(tmp_path / "nope.json"))


def test_load_schema_invalid_json(tmp_path) -> None:
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    with pytest.raises(SchemaDocumentError, match="not valid JSON"):
        _load_schema(str(p))


def test_load_schema_missing_graph_name() -> None:
    with pytest.raises(SchemaDocumentError, match="graphName"):
        _load_schema({"vertices": {}})


def test_load_schema_bad_graph_name() -> None:
    with pytest.raises(ValueError, match="Invalid graph name"):
        _load_schema({"graphName": "1bad", "vertices": {}})


def test_load_schema_vertices_wrong_type() -> None:
    with pytest.raises(SchemaDocumentError, match="must be objects"):
        _load_schema({"graphName": "g", "vertices": "not-a-dict"})


def test_load_schema_edge_missing_from_to() -> None:
    doc = {
        "graphName": "g",
        "edges": {"E": {"type": "object"}},
    }
    with pytest.raises(SchemaDocumentError, match="declare string 'from' and 'to'"):
        _load_schema(doc)


def test_load_schema_malformed_json_schema() -> None:
    doc = {
        "graphName": "g",
        "vertices": {"P": {"type": "object", "properties": "not-an-object"}},
    }
    with pytest.raises(SchemaDocumentError, match="Invalid JSON Schema"):
        _load_schema(doc)


def test_load_schema_relationship_missing_key() -> None:
    doc = {
        "graphName": "g",
        "vertices": {"A": {"type": "object"}},
        "relationships": [{"from": "A", "via": "X"}],  # missing "to" and "name"
    }
    with pytest.raises(SchemaDocumentError, match="missing required key"):
        _load_schema(doc)


# -- _schema_to_fields --


def test_schema_to_fields_carries_constraints(person_schema: GraphSchema) -> None:
    fields = _schema_to_fields(person_schema.vertices["Person"])
    by_name = {f["name"]: f for f in fields}

    assert by_name["name"]["type"] == "STRING"
    assert by_name["name"]["nullable"] is False  # in required[]
    assert by_name["name"]["minLength"] == 1

    assert by_name["age"]["type"] == "INTEGER"
    assert by_name["age"]["nullable"] is True
    assert by_name["age"]["minimum"] == 0
    assert by_name["age"]["maximum"] == 150

    assert by_name["role"]["enum"] == ["admin", "user", "guest"]
    assert by_name["email"]["format"] == "email"


def test_schema_to_fields_number_type() -> None:
    schema = _load_schema({
        "graphName": "g",
        "vertices": {
            "Money": {
                "type": "object",
                "properties": {"amount": {"type": "number"}},
            },
        },
    })
    fields = _schema_to_fields(schema.vertices["Money"])
    assert fields[0]["type"] == "FLOAT"


def test_schema_to_fields_nullable_via_type_array() -> None:
    schema = _load_schema({
        "graphName": "g",
        "vertices": {
            "V": {
                "type": "object",
                "properties": {"x": {"type": ["string", "null"]}},
            },
        },
    })
    fields = _schema_to_fields(schema.vertices["V"])
    assert fields[0]["type"] == "STRING"


# -- _validate_record (full / create) --


def test_validate_record_happy(person_schema: GraphSchema) -> None:
    _validate_record(
        person_schema.vertices["Person"],
        {"name": "Alice", "age": 30, "role": "admin"},
    )


def test_validate_record_missing_required(person_schema: GraphSchema) -> None:
    with pytest.raises(ValueError, match="name"):
        _validate_record(person_schema.vertices["Person"], {"age": 25})


def test_validate_record_enum_violation(person_schema: GraphSchema) -> None:
    with pytest.raises(ValueError, match="role"):
        _validate_record(
            person_schema.vertices["Person"],
            {"name": "A", "role": "root"},
        )


def test_validate_record_minimum_violation(person_schema: GraphSchema) -> None:
    with pytest.raises(ValueError, match="age"):
        _validate_record(
            person_schema.vertices["Person"],
            {"name": "A", "age": -1},
        )


def test_validate_record_strips_internal_keys(person_schema: GraphSchema) -> None:
    # _id, _label etc. from adapter output must not trip validation.
    _validate_record(
        person_schema.vertices["Person"],
        {"name": "Alice", "_id": 42, "_label": "Person"},
    )


# -- _validate_partial_record (update / PATCH semantics) --


def test_validate_partial_record_allows_missing_required(
    person_schema: GraphSchema,
) -> None:
    # PATCH with just age — "name" is required but not being changed.
    _validate_partial_record(person_schema.vertices["Person"], {"age": 40})


def test_validate_partial_record_still_checks_field_constraints(
    person_schema: GraphSchema,
) -> None:
    with pytest.raises(ValueError, match="role"):
        _validate_partial_record(person_schema.vertices["Person"], {"role": "root"})


def test_validate_partial_record_rejects_unknown_property(
    person_schema: GraphSchema,
) -> None:
    with pytest.raises(ValueError, match="not a declared property"):
        _validate_partial_record(
            person_schema.vertices["Person"],
            {"unknown_field": "x"},
        )


def test_validate_partial_record_allows_additional_when_schema_permits() -> None:
    schema = _load_schema({
        "graphName": "g",
        "vertices": {
            "P": {
                "type": "object",
                "additionalProperties": True,
                "properties": {"name": {"type": "string"}},
            },
        },
    })
    # Unknown field is fine because additionalProperties: true
    _validate_partial_record(schema.vertices["P"], {"drift_field": 123})


# -- AGEAdapter wiring --


def test_adapter_accepts_inline_schema(person_schema_doc: dict) -> None:
    adapter = AGEAdapter(graph_name="social", schema_json=person_schema_doc)
    assert adapter.schema is not None
    assert "Person" in adapter.schema.vertices


def test_adapter_accepts_schema_path(tmp_path, person_schema_doc: dict) -> None:
    p = tmp_path / "s.json"
    p.write_text(json.dumps(person_schema_doc))
    adapter = AGEAdapter(graph_name="social", schema_path=str(p))
    assert adapter.schema is not None


def test_adapter_rejects_both_path_and_json(person_schema_doc: dict) -> None:
    with pytest.raises(ValueError, match="not both"):
        AGEAdapter(
            graph_name="social",
            schema_path="/tmp/x.json",
            schema_json=person_schema_doc,
        )


def test_adapter_rejects_graph_name_mismatch(person_schema_doc: dict) -> None:
    with pytest.raises(ValueError, match="does not match"):
        AGEAdapter(graph_name="different", schema_json=person_schema_doc)


def test_adapter_no_schema_is_none() -> None:
    adapter = AGEAdapter(graph_name="g")
    assert adapter.schema is None
