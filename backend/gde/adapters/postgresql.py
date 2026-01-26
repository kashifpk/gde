"""
PostgreSQL adapter using asyncpg.

Uses SQL as the native query language and discovers relationships
via foreign key constraints.
"""

import re
from typing import Any

import asyncpg

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData


class PostgreSQLAdapter(DatabaseAdapter):
    """PostgreSQL adapter using asyncpg."""

    # PostgreSQL types that should be converted to int
    _INT_TYPES = {"integer", "bigint", "smallint", "serial", "bigserial", "smallserial"}

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        database: str = "postgres",
        user: str = "postgres",
        password: str = "",
        schema: str = "public",
    ):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.schema = schema
        self._pool: asyncpg.Pool | None = None

    def _convert_pk_value(self, value: str, pk_type: str) -> Any:
        """Convert primary key value to the appropriate Python type."""
        if pk_type in self._INT_TYPES:
            return int(value)
        # Add more conversions as needed (uuid, etc.)
        return value

    async def _get_pk_info(
        self, entity_name: str
    ) -> tuple[str, str]:
        """Get primary key column name and type for an entity.

        Returns:
            Tuple of (pk_column_name, pk_type)
        """
        structure = await self.get_structure(entity_name)
        pk = structure.primary_key

        if not pk:
            raise ValueError(f"Table {entity_name} has no primary key")

        pk_col = pk if isinstance(pk, str) else pk[0]

        # Find the type of the primary key column
        pk_type = "text"
        for field in structure.fields:
            if field["name"] == pk_col:
                pk_type = field["type"]
                break

        return pk_col, pk_type

    async def connect(self) -> None:
        """Create connection pool to PostgreSQL."""
        self._pool = await asyncpg.create_pool(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password,
            min_size=2,
            max_size=10,
        )

    async def disconnect(self) -> None:
        """Close the connection pool."""
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def health_check(self) -> bool:
        """Check if the database connection is healthy."""
        if not self._pool:
            return False
        try:
            async with self._pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            return True
        except Exception:
            return False

    async def list_entities(self) -> list[str]:
        """List all tables in the schema."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = $1
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """,
                self.schema,
            )
            return [row["table_name"] for row in rows]

    async def get_structure(self, entity_name: str) -> EntityStructure:
        """Get table structure including columns and primary key."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._pool.acquire() as conn:
            # Get columns
            columns = await conn.fetch(
                """
                SELECT
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length
                FROM information_schema.columns
                WHERE table_schema = $1 AND table_name = $2
                ORDER BY ordinal_position
                """,
                self.schema,
                entity_name,
            )

            # Get primary key
            pk_rows = await conn.fetch(
                """
                SELECT a.attname
                FROM pg_index i
                JOIN pg_attribute a ON a.attrelid = i.indrelid
                    AND a.attnum = ANY(i.indkey)
                WHERE i.indrelid = $1::regclass AND i.indisprimary
                """,
                f"{self.schema}.{entity_name}",
            )

            pk = [row["attname"] for row in pk_rows]

            return EntityStructure(
                name=entity_name,
                entity_type="table",
                fields=[
                    {
                        "name": col["column_name"],
                        "type": col["data_type"],
                        "nullable": col["is_nullable"] == "YES",
                        "default": col["column_default"],
                        "max_length": col["character_maximum_length"],
                    }
                    for col in columns
                ],
                primary_key=pk[0] if len(pk) == 1 else pk if pk else None,
            )

    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> EntityData:
        """Get rows from a table with optional filtering."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._pool.acquire() as conn:
            # Build query with optional filters
            query = f'SELECT * FROM "{self.schema}"."{entity_name}"'
            params: list[Any] = []

            if filters:
                conditions = []
                for i, (key, value) in enumerate(filters.items(), 1):
                    conditions.append(f'"{key}" = ${i}')
                    params.append(value)
                query += " WHERE " + " AND ".join(conditions)

            # Add pagination
            param_offset = len(params) + 1
            query += f" LIMIT ${param_offset} OFFSET ${param_offset + 1}"
            params.extend([limit, offset])

            rows = await conn.fetch(query, *params)

            # Get total count
            count_query = f'SELECT COUNT(*) FROM "{self.schema}"."{entity_name}"'
            if filters:
                count_params = list(filters.values())
                conditions = [
                    f'"{k}" = ${i}' for i, k in enumerate(filters.keys(), 1)
                ]
                count_query += " WHERE " + " AND ".join(conditions)
                total = await conn.fetchval(count_query, *count_params)
            else:
                total = await conn.fetchval(count_query)

            return EntityData(
                entity_name=entity_name,
                records=[dict(row) for row in rows],
                total_count=total,
                offset=offset,
                limit=limit,
            )

    async def get_record(
        self, entity_name: str, record_id: str
    ) -> dict[str, Any] | None:
        """Get a single record by primary key."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f'SELECT * FROM "{self.schema}"."{entity_name}" WHERE "{pk_col}" = $1',
                typed_id,
            )
            return dict(row) if row else None

    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,
        direction: str = "both",
    ) -> LinkedData:
        """Get related records via foreign keys."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        # Get typed record_id for this entity
        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        links: list[dict[str, Any]] = []

        async with self._pool.acquire() as conn:
            # Outbound: this table references other tables
            if direction in ("outbound", "both"):
                outbound_fks = await conn.fetch(
                    """
                    SELECT
                        kcu.column_name,
                        ccu.table_name AS foreign_table,
                        ccu.column_name AS foreign_column
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                        AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage ccu
                        ON ccu.constraint_name = tc.constraint_name
                        AND ccu.table_schema = tc.table_schema
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = $1
                    AND tc.table_name = $2
                    """,
                    self.schema,
                    entity_name,
                )

                for fk in outbound_fks:
                    if link_entity and fk["foreign_table"] != link_entity:
                        continue

                    # Get the FK value from our record
                    record = await self.get_record(entity_name, record_id)
                    if record and record.get(fk["column_name"]):
                        fk_value = record[fk["column_name"]]
                        related = await conn.fetch(
                            f"""SELECT * FROM "{self.schema}"."{fk["foreign_table"]}"
                            WHERE "{fk["foreign_column"]}" = $1""",
                            fk_value,
                        )
                        links.append(
                            {
                                "entity": fk["foreign_table"],
                                "relationship": f"{entity_name}.{fk['column_name']} -> "
                                f"{fk['foreign_table']}.{fk['foreign_column']}",
                                "direction": "outbound",
                                "records": [dict(r) for r in related],
                            }
                        )

            # Inbound: other tables reference this table
            if direction in ("inbound", "both"):
                inbound_fks = await conn.fetch(
                    """
                    SELECT
                        tc.table_name AS referencing_table,
                        kcu.column_name AS referencing_column,
                        ccu.column_name AS referenced_column
                    FROM information_schema.table_constraints tc
                    JOIN information_schema.key_column_usage kcu
                        ON tc.constraint_name = kcu.constraint_name
                        AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage ccu
                        ON ccu.constraint_name = tc.constraint_name
                        AND ccu.table_schema = tc.table_schema
                    WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_schema = $1
                    AND ccu.table_name = $2
                    """,
                    self.schema,
                    entity_name,
                )

                for fk in inbound_fks:
                    if link_entity and fk["referencing_table"] != link_entity:
                        continue

                    related = await conn.fetch(
                        f"""SELECT * FROM "{self.schema}"."{fk["referencing_table"]}"
                        WHERE "{fk["referencing_column"]}" = $1""",
                        typed_id,
                    )
                    links.append(
                        {
                            "entity": fk["referencing_table"],
                            "relationship": f"{fk['referencing_table']}.{fk['referencing_column']} -> "
                            f"{entity_name}.{fk['referenced_column']}",
                            "direction": "inbound",
                            "records": [dict(r) for r in related],
                        }
                    )

        return LinkedData(source_id=record_id, links=links)

    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        """Execute raw SQL query with optional named parameters."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._pool.acquire() as conn:
            # Convert named params to positional if needed
            if params:
                param_list: list[Any] = []

                def replace_param(match: re.Match[str]) -> str:
                    name = match.group(1)
                    param_list.append(params[name])
                    return f"${len(param_list)}"

                query = re.sub(r":(\w+)", replace_param, query)
                rows = await conn.fetch(query, *param_list)
            else:
                rows = await conn.fetch(query)
            return [dict(row) for row in rows]

    # -- CRUD operations --

    async def create_record(
        self, entity_name: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert a new record and return it."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        columns = list(data.keys())
        placeholders = [f"${i}" for i in range(1, len(columns) + 1)]

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                INSERT INTO "{self.schema}"."{entity_name}"
                ({", ".join(f'"{c}"' for c in columns)})
                VALUES ({", ".join(placeholders)})
                RETURNING *
                """,
                *data.values(),
            )
            return dict(row) if row else {}

    async def update_record(
        self, entity_name: str, record_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Update an existing record and return it."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        set_clauses = [f'"{k}" = ${i}' for i, k in enumerate(data.keys(), 1)]
        pk_param = len(data) + 1

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                f"""
                UPDATE "{self.schema}"."{entity_name}"
                SET {", ".join(set_clauses)}
                WHERE "{pk_col}" = ${pk_param}
                RETURNING *
                """,
                *data.values(),
                typed_id,
            )
            return dict(row) if row else {}

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        """Delete a record and return True if successful."""
        if not self._pool:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        async with self._pool.acquire() as conn:
            result = await conn.execute(
                f"""
                DELETE FROM "{self.schema}"."{entity_name}"
                WHERE "{pk_col}" = $1
                """,
                typed_id,
            )
            return result == "DELETE 1"
