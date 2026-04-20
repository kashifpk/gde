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
from typing import Any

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


async def _setup_age_connection(conn: AsyncConnection) -> None:
    """Load the AGE extension and set search_path on a new connection.

    Meant to be wired into psycopg_pool's `configure=` callback so every
    pooled connection is AGE-ready before use.
    """
    await conn.execute("SET search_path = ag_catalog, '$user', public")
    await conn.execute("LOAD 'age'")
