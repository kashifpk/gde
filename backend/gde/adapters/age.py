"""
Apache AGE adapter using psycopg3 (async).

Uses Cypher as the native query language, executed via PostgreSQL's
ag_catalog.cypher() function. Requires the AGE extension installed
on the target PostgreSQL instance.
"""

import json
import re
from typing import Any

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData

# Regex to parse agtype values like: {...}::vertex or {...}::edge
_AGTYPE_RE = re.compile(r"^(.+)::(vertex|edge|path)$", re.DOTALL)

# AGE labels and property names must be valid identifiers. Validating against
# this pattern before interpolating them into Cypher prevents injection via
# entity names or filter keys (AGE's cypher() accepts no bind parameters for
# the query body itself).
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# Mapping from Python types to schema type names
_TYPE_MAP = {
    str: "STRING",
    int: "INTEGER",
    float: "FLOAT",
    bool: "BOOLEAN",
    list: "JSON",
    dict: "JSON",
}


def _check_ident(name: str, kind: str = "identifier") -> str:
    """Validate a Cypher identifier (label, property key). Raises on mismatch."""
    if not isinstance(name, str) or not _IDENT_RE.match(name):
        raise ValueError(f"Invalid {kind}: {name!r}")
    return name


def _cypher_literal(val: Any) -> str:
    """Format a Python value as a safely-escaped Cypher literal.

    AGE's cypher() function does not support bind parameters for values
    embedded in the query body, so values must be escaped before interpolation.
    """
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
    """Parse an agtype string into a Python dict.

    AGE returns values like:
      {"id": 123, "label": "Person", "properties": {"name": "Alice"}}::vertex
    """
    if not isinstance(value, str):
        return value

    m = _AGTYPE_RE.match(value.strip())
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            return value
    # Try plain JSON
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return value


def _parse_return_columns(query: str) -> list[str]:
    """Extract column aliases from a Cypher RETURN clause.

    E.g. "MATCH (n) RETURN n, n.name AS name, count(*)" → ["n", "name", "col2"]
    """
    # Find the last RETURN keyword (not inside a string)
    upper = query.upper()
    idx = upper.rfind("RETURN ")
    if idx == -1:
        return ["result"]

    # Get everything after RETURN, strip trailing clauses (ORDER BY, SKIP, LIMIT)
    rest = query[idx + 7:]
    for stop_kw in ("ORDER BY", "SKIP", "LIMIT", "UNION"):
        stop_idx = rest.upper().find(stop_kw)
        if stop_idx != -1:
            rest = rest[:stop_idx]

    # Split by comma, extract alias or expression name
    parts = [p.strip() for p in rest.split(",")]
    columns = []
    for i, part in enumerate(parts):
        if not part:
            continue
        # Check for AS alias
        upper_part = part.upper()
        as_idx = upper_part.rfind(" AS ")
        if as_idx != -1:
            alias = part[as_idx + 4:].strip().strip("`\"")
            columns.append(alias)
        else:
            # Use the expression as-is if it's a simple identifier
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


class AGEAdapter(DatabaseAdapter):
    """Apache AGE adapter using psycopg3 async."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        database: str = "postgres",
        user: str = "postgres",
        password: str = "",
        graph_name: str = "graph",
    ):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.graph_name = _check_ident(graph_name, "graph name")
        self._pool: AsyncConnectionPool | None = None

    def _dsn(self) -> str:
        return (
            f"host={self.host} port={self.port} dbname={self.database} "
            f"user={self.user} password={self.password}"
        )

    async def _setup_connection(self, conn: AsyncConnection) -> None:
        """Set up AGE extension on a connection."""
        await conn.execute("SET search_path = ag_catalog, '$user', public")
        await conn.execute("LOAD 'age'")

    async def _cypher(
        self,
        query: str,
        columns: list[str] | None = None,
        col_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Execute a Cypher query via ag_catalog.cypher() and return parsed results.

        Args:
            query: Cypher query string
            columns: Column names for the result set
            col_types: Column types (default: all agtype)
        """
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        if columns is None:
            columns = ["result"]
        if col_types is None:
            col_types = ["agtype"] * len(columns)

        col_defs = ", ".join(f"{c} {t}" for c, t in zip(columns, col_types))
        sql = f"SELECT * FROM cypher('{self.graph_name}', $$ {query} $$) AS ({col_defs})"

        async with self._pool.connection() as conn:
            await self._setup_connection(conn)
            cursor = await conn.execute(sql)
            rows = await cursor.fetchall()

        results = []
        for row in rows:
            record: dict[str, Any] = {}
            for i, col_name in enumerate(columns):
                record[col_name] = _parse_agtype(row[i])
            results.append(record)

        return results

    async def _sql(self, query: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
        """Execute a raw SQL query and return results as dicts."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._pool.connection() as conn:
            cursor = await conn.execute(query, params, prepare=False)
            if cursor.description is None:
                return []
            col_names = [desc.name for desc in cursor.description]
            rows = await cursor.fetchall()
            return [dict(zip(col_names, row)) for row in rows]

    # -- Connection lifecycle --

    async def connect(self) -> None:
        self._pool = AsyncConnectionPool(
            conninfo=self._dsn(),
            min_size=2,
            max_size=10,
            open=False,
        )
        await self._pool.open()

        # Verify AGE extension is available and create graph if needed
        async with self._pool.connection() as conn:
            await self._setup_connection(conn)
            # Check if graph exists
            row = await (
                await conn.execute(
                    "SELECT count(*) FROM ag_catalog.ag_graph WHERE name = %s",
                    (self.graph_name,),
                )
            ).fetchone()
            if row and row[0] == 0:
                await conn.execute(
                    f"SELECT create_graph('{self.graph_name}')"
                )

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def health_check(self) -> bool:
        if not self._pool:
            return False
        try:
            async with self._pool.connection() as conn:
                await self._setup_connection(conn)
                await conn.execute(
                    f"SELECT * FROM cypher('{self.graph_name}', $$ RETURN 1 $$) AS (r agtype)"
                )
            return True
        except Exception:
            return False

    # -- Discovery --

    async def list_entities(self) -> list[str]:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        rows = await self._sql(
            "SELECT name, kind FROM ag_catalog.ag_label "
            "WHERE graph = (SELECT graphid FROM ag_catalog.ag_graph WHERE name = %s) "
            "AND name != '_ag_label_vertex' AND name != '_ag_label_edge'",
            (self.graph_name,),
        )
        return sorted(row["name"] for row in rows)

    # -- Structure --

    async def get_structure(self, entity_name: str) -> EntityStructure:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        # Determine if vertex or edge label
        rows = await self._sql(
            "SELECT kind FROM ag_catalog.ag_label "
            "WHERE graph = (SELECT graphid FROM ag_catalog.ag_graph WHERE name = %s) "
            "AND name = %s",
            (self.graph_name, entity_name),
        )

        if not rows:
            raise ValueError(f"Label '{entity_name}' not found in graph '{self.graph_name}'")

        kind = rows[0]["kind"]
        is_edge = kind == "e"
        entity_type = "edge" if is_edge else "vertex"

        # Infer fields from a sample
        fields: list[dict[str, Any]] = [
            {"name": "_id", "type": "INTEGER", "nullable": False},
        ]

        try:
            if is_edge:
                results = await self._cypher(
                    f"MATCH ()-[e:{entity_name}]->() RETURN e LIMIT 1",
                    columns=["e"],
                )
            else:
                results = await self._cypher(
                    f"MATCH (n:{entity_name}) RETURN n LIMIT 1",
                    columns=["n"],
                )

            if results:
                sample = results[0].get("e" if is_edge else "n", {})
                props = sample.get("properties", {}) if isinstance(sample, dict) else {}
                for key, value in props.items():
                    fields.append(
                        {
                            "name": key,
                            "type": _TYPE_MAP.get(type(value), "STRING"),
                            "nullable": True,
                        }
                    )
        except Exception:
            pass  # No data yet — return minimal structure

        return EntityStructure(
            name=entity_name,
            entity_type=entity_type,
            fields=fields,
            primary_key="_id",
            source_entity="_start_id" if is_edge else None,
            target_entity="_end_id" if is_edge else None,
        )

    # -- Data --

    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> EntityData:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")
        limit = int(limit)
        offset = int(offset)

        # Build filter clause with validated keys and escaped values.
        filter_clause = ""
        if filters:
            conditions = [
                f"n.{_check_ident(key, 'property name')} = {_cypher_literal(value)}"
                for key, value in filters.items()
            ]
            filter_clause = "WHERE " + " AND ".join(conditions)

        # Get data
        results = await self._cypher(
            f"MATCH (n:{entity_name}) {filter_clause} RETURN n SKIP {offset} LIMIT {limit}",
            columns=["n"],
        )

        records = []
        for r in results:
            parsed = r.get("n", {})
            if isinstance(parsed, dict):
                records.append(_vertex_to_record(parsed))
            else:
                records.append({"result": parsed})

        # Get count
        try:
            count_results = await self._cypher(
                f"MATCH (n:{entity_name}) {filter_clause} RETURN count(n)",
                columns=["cnt"],
            )
            total = count_results[0]["cnt"] if count_results else None
            if isinstance(total, str):
                total = int(total)
        except Exception:
            total = None

        return EntityData(
            entity_name=entity_name,
            records=records,
            total_count=total,
            offset=offset,
            limit=limit,
        )

    async def get_record(
        self, entity_name: str, record_id: str
    ) -> dict[str, Any] | None:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        try:
            record_id_int = int(record_id)
        except ValueError:
            return None

        results = await self._cypher(
            f"MATCH (n:{entity_name}) WHERE id(n) = {record_id_int} RETURN n",
            columns=["n"],
        )

        if not results:
            return None

        parsed = results[0].get("n", {})
        if isinstance(parsed, dict):
            return _vertex_to_record(parsed)
        return None

    # -- Links --

    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,
        direction: str = "both",
    ) -> LinkedData:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")
        if link_entity is not None:
            _check_ident(link_entity, "label")

        try:
            record_id_int = int(record_id)
        except ValueError:
            return LinkedData(source_id=record_id, links=[])

        # Build direction pattern
        if direction == "outbound":
            pattern = f"MATCH (n)-[e]->(m) WHERE id(n) = {record_id_int}"
        elif direction == "inbound":
            pattern = f"MATCH (n)<-[e]-(m) WHERE id(n) = {record_id_int}"
        else:
            pattern = f"MATCH (n)-[e]-(m) WHERE id(n) = {record_id_int}"

        results = await self._cypher(
            f"{pattern} RETURN e, m",
            columns=["e", "m"],
        )

        links: list[dict[str, Any]] = []
        for r in results:
            edge_parsed = r.get("e", {})
            vertex_parsed = r.get("m", {})

            if not isinstance(edge_parsed, dict) or not isinstance(vertex_parsed, dict):
                continue

            edge_label = edge_parsed.get("label", "")
            if link_entity and edge_label != link_entity:
                continue

            vertex_label = vertex_parsed.get("label", "unknown")
            edge_dir = (
                "outbound"
                if edge_parsed.get("start_id") == record_id_int
                else "inbound"
            )

            links.append(
                {
                    "entity": vertex_label,
                    "relationship": edge_label,
                    "direction": edge_dir,
                    "records": [_vertex_to_record(vertex_parsed)],
                }
            )

        return LinkedData(source_id=record_id, links=links)

    # -- Native queries --

    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        # Determine if this looks like Cypher (MATCH, CREATE, MERGE, etc.) or SQL
        stripped = query.strip().upper()
        is_cypher = any(
            stripped.startswith(kw)
            for kw in ("MATCH", "CREATE", "MERGE", "DELETE", "RETURN", "WITH", "OPTIONAL")
        )

        if is_cypher:
            # Parse RETURN clause to determine column count and names
            columns = _parse_return_columns(query)
            results = await self._cypher(query, columns=columns)
            clean = []
            for r in results:
                row: dict[str, Any] = {}
                for col in columns:
                    val = r.get(col)
                    if isinstance(val, dict) and "properties" in val:
                        # Flatten vertex/edge into readable form
                        if "start_id" in val:
                            row[col] = _edge_to_record(val)
                        else:
                            row[col] = _vertex_to_record(val)
                    else:
                        row[col] = val
                clean.append(row)
            return clean
        else:
            # Execute as plain SQL
            return await self._sql(query, tuple(params.values()) if params else None)

    # -- CRUD --

    async def create_record(
        self, entity_name: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        # Build property map for Cypher with validated keys and escaped values.
        props = ", ".join(
            f"{_check_ident(k, 'property name')}: {_cypher_literal(v)}"
            for k, v in data.items()
            if not k.startswith("_")
        )
        query = f"CREATE (n:{entity_name} {{{props}}}) RETURN n"
        results = await self._cypher(query, columns=["n"])

        if results:
            parsed = results[0].get("n", {})
            if isinstance(parsed, dict):
                return _vertex_to_record(parsed)
        return data

    async def update_record(
        self, entity_name: str, record_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        try:
            record_id_int = int(record_id)
        except ValueError:
            raise ValueError(f"Invalid record ID: {record_id}")

        # Build SET clause with validated keys and escaped values.
        set_parts = [
            f"n.{_check_ident(k, 'property name')} = {_cypher_literal(v)}"
            for k, v in data.items()
            if not k.startswith("_")
        ]
        set_clause = ", ".join(set_parts)

        query = f"MATCH (n:{entity_name}) WHERE id(n) = {record_id_int} SET {set_clause} RETURN n"
        results = await self._cypher(query, columns=["n"])

        if results:
            parsed = results[0].get("n", {})
            if isinstance(parsed, dict):
                return _vertex_to_record(parsed)
        return data

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        try:
            record_id_int = int(record_id)
        except ValueError:
            return False

        query = f"MATCH (n:{entity_name}) WHERE id(n) = {record_id_int} DETACH DELETE n RETURN true"
        try:
            results = await self._cypher(query, columns=["result"])
            return len(results) > 0
        except Exception:
            return False
