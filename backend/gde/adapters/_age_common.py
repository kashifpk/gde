"""
Shared helpers for Apache AGE adapters.

Apache AGE exposes its Cypher interface through PostgreSQL's
`ag_catalog.cypher()` function, which does NOT accept bind parameters
for values embedded in the Cypher query body. That makes safe value
interpolation the adapters' responsibility, hence the identifier /
literal helpers here.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from psycopg import AsyncConnection

# Parse agtype suffixes: `{...}::vertex`, `{...}::edge`, `{...}::path`
_AGTYPE_RE = re.compile(r"^(.+)::(vertex|edge|path)$", re.DOTALL)

# AGE labels, graph names, and property keys must be valid identifiers.
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Python type -> adapter schema type
_TYPE_MAP = {
    str: "STRING",
    int: "INTEGER",
    float: "FLOAT",
    bool: "BOOLEAN",
    list: "JSON",
    dict: "JSON",
}


def _check_ident(name: str, kind: str = "identifier") -> str:
    """Validate a Cypher identifier (label, property key, graph name).

    Raises ValueError on mismatch.
    """
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"Invalid {kind}: {name!r}")
    return name


def _cypher_literal(val: Any) -> str:
    """Format a Python value as a safely-escaped Cypher literal."""
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        escaped = (
            val.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
        )
        return f"'{escaped}'"
    if isinstance(val, list):
        return "[" + ", ".join(_cypher_literal(v) for v in val) + "]"
    if isinstance(val, dict):
        return (
            "{"
            + ", ".join(
                f"{_check_ident(k, 'property key')}: {_cypher_literal(v)}"
                for k, v in val.items()
            )
            + "}"
        )
    return _cypher_literal(str(val))


def _parse_agtype(value: Any) -> Any:
    """Parse an agtype string into a Python object.

    AGE returns values like:
        {"id": 123, "label": "Person", "properties": {...}}::vertex
    """
    if not isinstance(value, str):
        return value

    m = _AGTYPE_RE.match(value.strip())
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            return value
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return value


def _parse_return_columns(query: str) -> list[str]:
    """Extract column aliases from a Cypher RETURN clause.

    Falls back to `col{i}` for non-identifier expressions.
    """
    upper = query.upper()
    idx = upper.rfind("RETURN ")
    if idx == -1:
        return ["result"]

    rest = query[idx + 7:]
    for stop_kw in ("ORDER BY", "SKIP", "LIMIT", "UNION"):
        stop_idx = rest.upper().find(stop_kw)
        if stop_idx != -1:
            rest = rest[:stop_idx]

    parts = [p.strip() for p in rest.split(",")]
    columns: list[str] = []
    for i, part in enumerate(parts):
        if not part:
            continue
        upper_part = part.upper()
        as_idx = upper_part.rfind(" AS ")
        if as_idx != -1:
            alias = part[as_idx + 4:].strip().strip("`\"")
            columns.append(alias)
        else:
            clean = part.strip()
            if clean.isidentifier():
                columns.append(clean)
            else:
                columns.append(f"col{i}")

    return columns if columns else ["result"]


def _vertex_to_record(parsed: dict[str, Any]) -> dict[str, Any]:
    """Flatten a parsed AGE vertex into a simple record dict."""
    props = parsed.get("properties", {})
    record: dict[str, Any] = {"_id": parsed.get("id"), "_label": parsed.get("label")}
    record.update(props)
    return record


def _edge_to_record(parsed: dict[str, Any]) -> dict[str, Any]:
    """Flatten a parsed AGE edge into a simple record dict."""
    props = parsed.get("properties", {})
    record: dict[str, Any] = {
        "_id": parsed.get("id"),
        "_label": parsed.get("label"),
        "_start_id": parsed.get("start_id"),
        "_end_id": parsed.get("end_id"),
    }
    record.update(props)
    return record


# -- Schema document --
#
# See AGE_ADAPTER_PLAN.md for the envelope shape. Summary:
#
#     {
#       "graphName": "social",
#       "exportedAt": "...", "exporterVersion": "...",
#       "vertices": {LABEL: <JSON Schema>, ...},
#       "edges":    {LABEL: <JSON Schema> + {"from": L, "to": L}, ...},
#       "relationships": [{"from":..., "via":..., "to":..., "name":..., "cardinality":...}]
#     }

# JSON-Schema primitive "type" → adapter schema type name.
_JSON_TYPE_MAP = {
    "string": "STRING",
    "integer": "INTEGER",
    "number": "FLOAT",
    "boolean": "BOOLEAN",
    "array": "JSON",
    "object": "JSON",
    "null": "STRING",
}


@dataclass
class LabelSchema:
    """Compiled schema for a single vertex or edge label."""

    label: str
    raw: dict[str, Any]
    validator: Draft202012Validator
    additional_properties: bool
    # Edges only:
    from_label: str | None = None
    to_label: str | None = None


@dataclass
class Relationship:
    """A named traversal between labels, used for UX display."""

    name: str
    from_label: str
    via: str
    to_label: str
    cardinality: str = "many"


@dataclass
class GraphSchema:
    """Parsed, validated, compiled schema document."""

    graph_name: str
    vertices: dict[str, LabelSchema] = field(default_factory=dict)
    edges: dict[str, LabelSchema] = field(default_factory=dict)
    relationships: list[Relationship] = field(default_factory=list)
    exported_at: str | None = None
    exporter_version: str | None = None

    def label(self, name: str) -> LabelSchema | None:
        """Return the vertex or edge schema for `name`, whichever matches."""
        return self.vertices.get(name) or self.edges.get(name)

    def all_labels(self) -> list[str]:
        return sorted(set(self.vertices) | set(self.edges))


class SchemaDocumentError(ValueError):
    """Raised when the schema document envelope is malformed."""


def _compile_label(
    label: str, raw: dict[str, Any], is_edge: bool
) -> LabelSchema:
    if not isinstance(raw, dict):
        raise SchemaDocumentError(
            f"Schema for label {label!r} must be an object, got {type(raw).__name__}"
        )
    # Normalize: require an object type so Draft202012Validator does the right thing.
    if raw.get("type", "object") != "object":
        raise SchemaDocumentError(
            f"Schema for label {label!r} must be a JSON Schema object (type: object)"
        )
    # Validate the schema itself — surfaces author errors at load time.
    try:
        Draft202012Validator.check_schema(raw)
    except Exception as e:
        raise SchemaDocumentError(f"Invalid JSON Schema for label {label!r}: {e}") from e

    validator = Draft202012Validator(raw)
    additional = bool(raw.get("additionalProperties", False))

    if is_edge:
        from_label = raw.get("from")
        to_label = raw.get("to")
        if not isinstance(from_label, str) or not isinstance(to_label, str):
            raise SchemaDocumentError(
                f"Edge {label!r} must declare string 'from' and 'to' labels"
            )
        _check_ident(from_label, "from label")
        _check_ident(to_label, "to label")
        return LabelSchema(
            label=label,
            raw=raw,
            validator=validator,
            additional_properties=additional,
            from_label=from_label,
            to_label=to_label,
        )
    return LabelSchema(
        label=label,
        raw=raw,
        validator=validator,
        additional_properties=additional,
    )


def _load_schema(source: str | Path | dict[str, Any]) -> GraphSchema:
    """Load and compile a schema document from a path, Path, or in-memory dict.

    Raises SchemaDocumentError on any envelope problem and propagates the
    underlying jsonschema error when individual label schemas are malformed.
    """
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise SchemaDocumentError(f"Schema file not found: {path}")
        try:
            doc = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            raise SchemaDocumentError(f"Schema file is not valid JSON: {e}") from e
    elif isinstance(source, dict):
        doc = source
    else:
        raise SchemaDocumentError(
            f"Schema source must be a path or dict, got {type(source).__name__}"
        )

    if not isinstance(doc, dict):
        raise SchemaDocumentError("Schema document root must be an object")

    graph_name = doc.get("graphName")
    if not isinstance(graph_name, str):
        raise SchemaDocumentError("Schema document missing required string 'graphName'")
    _check_ident(graph_name, "graph name")

    vertices_raw = doc.get("vertices", {}) or {}
    edges_raw = doc.get("edges", {}) or {}
    if not isinstance(vertices_raw, dict) or not isinstance(edges_raw, dict):
        raise SchemaDocumentError("'vertices' and 'edges' must be objects")

    vertices: dict[str, LabelSchema] = {}
    for label, raw in vertices_raw.items():
        _check_ident(label, "vertex label")
        vertices[label] = _compile_label(label, raw, is_edge=False)

    edges: dict[str, LabelSchema] = {}
    for label, raw in edges_raw.items():
        _check_ident(label, "edge label")
        edges[label] = _compile_label(label, raw, is_edge=True)

    relationships: list[Relationship] = []
    for i, rel in enumerate(doc.get("relationships", []) or []):
        if not isinstance(rel, dict):
            raise SchemaDocumentError(f"relationships[{i}] must be an object")
        try:
            relationships.append(
                Relationship(
                    name=str(rel["name"]),
                    from_label=_check_ident(str(rel["from"]), "from label"),
                    via=_check_ident(str(rel["via"]), "via label"),
                    to_label=_check_ident(str(rel["to"]), "to label"),
                    cardinality=str(rel.get("cardinality", "many")),
                )
            )
        except KeyError as e:
            raise SchemaDocumentError(
                f"relationships[{i}] missing required key {e}"
            ) from e

    return GraphSchema(
        graph_name=graph_name,
        vertices=vertices,
        edges=edges,
        relationships=relationships,
        exported_at=doc.get("exportedAt") if isinstance(doc.get("exportedAt"), str) else None,
        exporter_version=doc.get("exporterVersion") if isinstance(doc.get("exporterVersion"), str) else None,
    )


def _schema_field_type(prop_schema: dict[str, Any]) -> str:
    """Map a JSON-Schema property subschema to an adapter type name."""
    t = prop_schema.get("type")
    if isinstance(t, list):
        # Pick first non-"null" type.
        for candidate in t:
            if candidate != "null":
                return _JSON_TYPE_MAP.get(candidate, "STRING")
        return "STRING"
    if isinstance(t, str):
        return _JSON_TYPE_MAP.get(t, "STRING")
    if "enum" in prop_schema:
        return "STRING"
    return "STRING"


def _schema_to_fields(label_schema: LabelSchema) -> list[dict[str, Any]]:
    """Project a LabelSchema's properties into EntityStructure.fields entries.

    Carries through validation hints (enum, pattern, format, min/max, description)
    so the frontend can render richer inputs.
    """
    raw = label_schema.raw
    properties: dict[str, Any] = raw.get("properties", {}) or {}
    required: set[str] = set(raw.get("required", []) or [])

    fields_out: list[dict[str, Any]] = []
    for name, prop_schema in properties.items():
        if not isinstance(prop_schema, dict):
            continue
        entry: dict[str, Any] = {
            "name": name,
            "type": _schema_field_type(prop_schema),
            "nullable": name not in required,
        }
        for key in ("enum", "pattern", "format", "minimum", "maximum",
                    "minLength", "maxLength", "description", "default"):
            if key in prop_schema:
                entry[key] = prop_schema[key]
        fields_out.append(entry)
    return fields_out


def _validate_record(
    label_schema: LabelSchema, data: dict[str, Any]
) -> None:
    """Validate `data` against the label's JSON Schema.

    Strips adapter-internal keys (those starting with `_`) before validation,
    since those are assigned by AGE, not supplied by the caller. Raises
    ValueError with a flat, human-readable summary on failure.
    """
    payload = {k: v for k, v in data.items() if not k.startswith("_")}
    errors = sorted(
        label_schema.validator.iter_errors(payload),
        key=lambda e: list(e.absolute_path),
    )
    if not errors:
        return
    summary = "; ".join(
        f"{'.'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in errors
    )
    raise ValueError(f"Schema validation failed for {label_schema.label!r}: {summary}")


def _validate_partial_record(
    label_schema: LabelSchema, data: dict[str, Any]
) -> None:
    """Validate only the supplied keys against their property subschemas.

    Used for PATCH-style updates where `required` should not fire just
    because the caller is touching a subset of fields. Unknown keys are
    rejected unless the label's schema allows additionalProperties.
    """
    payload = {k: v for k, v in data.items() if not k.startswith("_")}
    properties = label_schema.raw.get("properties", {}) or {}
    allow_additional = label_schema.additional_properties

    errors: list[str] = []
    for key, value in payload.items():
        prop_schema = properties.get(key)
        if prop_schema is None:
            if not allow_additional:
                errors.append(f"{key}: not a declared property")
            continue
        validator = Draft202012Validator(prop_schema)
        for err in validator.iter_errors(value):
            errors.append(f"{key}: {err.message}")
    if errors:
        raise ValueError(
            f"Schema validation failed for {label_schema.label!r}: {'; '.join(errors)}"
        )


async def _setup_age_connection(conn: AsyncConnection) -> None:
    """Load the AGE extension and set search_path on a new connection.

    Meant to be wired into psycopg_pool's `configure=` callback so every
    pooled connection is AGE-ready before use.
    """
    await conn.execute("SET search_path = ag_catalog, '$user', public")
    await conn.execute("LOAD 'age'")
