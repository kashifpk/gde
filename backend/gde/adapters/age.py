"""
Apache AGE adapter using psycopg3 (async).

Uses Cypher as the native query language, executed via PostgreSQL's
ag_catalog.cypher() function. Requires the AGE extension installed
on the target PostgreSQL instance.
"""

from typing import Any

from psycopg_pool import AsyncConnectionPool

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData
from ._age_common import (
    _TYPE_MAP,
    GraphSchema,
    _check_ident,
    _cypher_literal,
    _edge_to_record,
    _load_schema,
    _parse_agtype,
    _parse_return_columns,
    _schema_to_fields,
    _setup_age_connection,
    _validate_partial_record,
    _validate_record,
    _vertex_to_record,
)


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
        schema_path: str | None = None,
        schema_json: dict[str, Any] | None = None,
    ):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.graph_name = _check_ident(graph_name, "graph name")
        self._pool: AsyncConnectionPool | None = None

        # Optional schema: exactly one of schema_path / schema_json may be set.
        if schema_path is not None and schema_json is not None:
            raise ValueError(
                "AGEAdapter: pass schema_path OR schema_json, not both"
            )
        self.schema: GraphSchema | None = None
        if schema_path is not None:
            self.schema = _load_schema(schema_path)
        elif schema_json is not None:
            self.schema = _load_schema(schema_json)

        if self.schema is not None and self.schema.graph_name != self.graph_name:
            raise ValueError(
                f"Schema graphName {self.schema.graph_name!r} does not match "
                f"adapter graph_name {self.graph_name!r}"
            )

    def _dsn(self) -> str:
        return (
            f"host={self.host} port={self.port} dbname={self.database} "
            f"user={self.user} password={self.password}"
        )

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
            await _setup_age_connection(conn)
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
            await _setup_age_connection(conn)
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
                await _setup_age_connection(conn)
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
        live = {row["name"] for row in rows}
        if self.schema is not None:
            return sorted(live | set(self.schema.all_labels()))
        return sorted(live)

    # -- Structure --

    async def get_structure(self, entity_name: str) -> EntityStructure:
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        _check_ident(entity_name, "label")

        # Schema-first: if the label is declared in the loaded schema, project
        # its JSON-Schema properties into the structure. Falls through to live
        # sampling for labels the schema doesn't cover.
        if self.schema is not None:
            label_schema = self.schema.label(entity_name)
            if label_schema is not None:
                is_edge = entity_name in self.schema.edges
                fields: list[dict[str, Any]] = [
                    {"name": "_id", "type": "INTEGER", "nullable": False},
                ]
                fields.extend(_schema_to_fields(label_schema))
                return EntityStructure(
                    name=entity_name,
                    entity_type="edge" if is_edge else "vertex",
                    fields=fields,
                    primary_key="_id",
                    source_entity=label_schema.from_label if is_edge else None,
                    target_entity=label_schema.to_label if is_edge else None,
                )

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
        fields = [
            {"name": "_id", "type": "INTEGER", "nullable": False},
        ]
        sampled_source_label: str | None = None
        sampled_target_label: str | None = None

        try:
            if is_edge:
                # Pull one edge plus its endpoint labels so the structure can
                # report the type names it connects — not the pointer fields.
                # When the first label() list is empty or the query fails,
                # source/target stay None (correct for a not-yet-populated
                # edge collection).
                results = await self._cypher(
                    f"MATCH (src)-[e:{entity_name}]->(dst) "
                    f"RETURN e, labels(src) AS src_labels, labels(dst) AS dst_labels LIMIT 1",
                    columns=["e", "src_labels", "dst_labels"],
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
                if is_edge:
                    src_labels = results[0].get("src_labels")
                    dst_labels = results[0].get("dst_labels")
                    if isinstance(src_labels, list) and src_labels:
                        sampled_source_label = str(src_labels[0])
                    if isinstance(dst_labels, list) and dst_labels:
                        sampled_target_label = str(dst_labels[0])
        except Exception:
            pass  # No data yet — return minimal structure

        return EntityStructure(
            name=entity_name,
            entity_type=entity_type,
            fields=fields,
            primary_key="_id",
            source_entity=sampled_source_label if is_edge else None,
            target_entity=sampled_target_label if is_edge else None,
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

        if self.schema is not None:
            label_schema = self.schema.label(entity_name)
            if label_schema is not None:
                _validate_record(label_schema, data)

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

        if self.schema is not None:
            label_schema = self.schema.label(entity_name)
            if label_schema is not None:
                _validate_partial_record(label_schema, data)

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
