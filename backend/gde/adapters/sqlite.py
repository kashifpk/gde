"""
SQLite adapter using aiosqlite.

Uses SQL as the native query language and discovers relationships
via PRAGMA foreign_key_list.
"""

import re
from typing import Any

import aiosqlite

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData


class SQLiteAdapter(DatabaseAdapter):
    """SQLite adapter using aiosqlite."""

    def __init__(self, path: str = ":memory:"):
        self.path = path
        self._conn: aiosqlite.Connection | None = None

    def _convert_pk_value(self, value: str, pk_type: str) -> Any:
        """Convert primary key value to the appropriate Python type."""
        if "int" in pk_type.lower():
            return int(value)
        if "real" in pk_type.lower() or "float" in pk_type.lower():
            return float(value)
        return value

    async def _get_pk_info(self, entity_name: str) -> tuple[str, str]:
        """Get primary key column name and type for an entity."""
        structure = await self.get_structure(entity_name)
        pk = structure.primary_key

        if not pk:
            raise ValueError(f"Table {entity_name} has no primary key")

        pk_col = pk if isinstance(pk, str) else pk[0]

        pk_type = "TEXT"
        for field in structure.fields:
            if field["name"] == pk_col:
                pk_type = field["type"]
                break

        return pk_col, pk_type

    async def connect(self) -> None:
        """Open connection to SQLite database file."""
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON")

    async def disconnect(self) -> None:
        """Close the database connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def health_check(self) -> bool:
        """Check if the database connection is healthy."""
        if not self._conn:
            return False
        try:
            async with self._conn.execute("SELECT 1") as cursor:
                await cursor.fetchone()
            return True
        except Exception:
            return False

    async def list_entities(self) -> list[str]:
        """List all user tables in the database."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        ) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def get_structure(self, entity_name: str) -> EntityStructure:
        """Get table structure including columns and primary key."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        async with self._conn.execute(
            f'PRAGMA table_info("{entity_name}")'
        ) as cursor:
            columns = await cursor.fetchall()

        # PRAGMA table_info returns: cid, name, type, notnull, dflt_value, pk
        fields = []
        pk_columns = []
        for col in columns:
            fields.append(
                {
                    "name": col[1],
                    "type": col[2] or "TEXT",
                    "nullable": not col[3],
                    "default": col[4],
                }
            )
            if col[5]:  # pk > 0 means it's part of the primary key
                pk_columns.append(col[1])

        return EntityStructure(
            name=entity_name,
            entity_type="table",
            fields=fields,
            primary_key=pk_columns[0] if len(pk_columns) == 1 else pk_columns if pk_columns else None,
        )

    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> EntityData:
        """Get rows from a table with optional filtering."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        query = f'SELECT * FROM "{entity_name}"'
        params: list[Any] = []

        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(f'"{key}" = ?')
                params.append(value)
            query += " WHERE " + " AND ".join(conditions)

        # Get total count
        count_query = f'SELECT COUNT(*) FROM "{entity_name}"'
        count_params: list[Any] = []
        if filters:
            count_conditions = [f'"{k}" = ?' for k in filters]
            count_query += " WHERE " + " AND ".join(count_conditions)
            count_params = list(filters.values())

        async with self._conn.execute(count_query, count_params) as cursor:
            row = await cursor.fetchone()
            total = row[0] if row else 0

        # Add pagination
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        async with self._conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            # Convert Row objects to dicts
            if rows:
                col_names = [desc[0] for desc in cursor.description]
                records = [dict(zip(col_names, row)) for row in rows]
            else:
                records = []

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
        """Get a single record by primary key."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        async with self._conn.execute(
            f'SELECT * FROM "{entity_name}" WHERE "{pk_col}" = ?',
            [typed_id],
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                col_names = [desc[0] for desc in cursor.description]
                return dict(zip(col_names, row))
            return None

    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,
        direction: str = "both",
    ) -> LinkedData:
        """Get related records via foreign keys."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        links: list[dict[str, Any]] = []

        # Outbound: this table references other tables
        if direction in ("outbound", "both"):
            async with self._conn.execute(
                f'PRAGMA foreign_key_list("{entity_name}")'
            ) as cursor:
                fks = await cursor.fetchall()

            # PRAGMA foreign_key_list returns: id, seq, table, from, to
            for fk in fks:
                foreign_table = fk[2]
                from_col = fk[3]
                to_col = fk[4]

                if link_entity and foreign_table != link_entity:
                    continue

                # Get the FK value from our record
                record = await self.get_record(entity_name, record_id)
                if record and record.get(from_col) is not None:
                    fk_value = record[from_col]
                    async with self._conn.execute(
                        f'SELECT * FROM "{foreign_table}" WHERE "{to_col}" = ?',
                        [fk_value],
                    ) as cursor:
                        rows = await cursor.fetchall()
                        if rows:
                            col_names = [desc[0] for desc in cursor.description]
                            related = [dict(zip(col_names, r)) for r in rows]
                        else:
                            related = []

                    links.append(
                        {
                            "entity": foreign_table,
                            "relationship": f"{entity_name}.{from_col} -> {foreign_table}.{to_col}",
                            "direction": "outbound",
                            "records": related,
                        }
                    )

        # Inbound: other tables reference this table
        if direction in ("inbound", "both"):
            # Get all tables and check their foreign keys
            all_tables = await self.list_entities()
            for other_table in all_tables:
                if other_table == entity_name:
                    continue

                async with self._conn.execute(
                    f'PRAGMA foreign_key_list("{other_table}")'
                ) as cursor:
                    fks = await cursor.fetchall()

                for fk in fks:
                    foreign_table = fk[2]
                    from_col = fk[3]
                    to_col = fk[4]

                    if foreign_table != entity_name:
                        continue
                    if link_entity and other_table != link_entity:
                        continue

                    async with self._conn.execute(
                        f'SELECT * FROM "{other_table}" WHERE "{from_col}" = ?',
                        [typed_id],
                    ) as cursor:
                        rows = await cursor.fetchall()
                        if rows:
                            col_names = [desc[0] for desc in cursor.description]
                            related = [dict(zip(col_names, r)) for r in rows]
                        else:
                            related = []

                    links.append(
                        {
                            "entity": other_table,
                            "relationship": f"{other_table}.{from_col} -> {entity_name}.{to_col}",
                            "direction": "inbound",
                            "records": related,
                        }
                    )

        return LinkedData(source_id=record_id, links=links)

    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        """Execute raw SQL query with optional named parameters."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        if params:
            # Convert :name params to ? positional
            param_list: list[Any] = []

            def replace_param(match: re.Match[str]) -> str:
                name = match.group(1)
                param_list.append(params[name])
                return "?"

            query = re.sub(r":(\w+)", replace_param, query)
            async with self._conn.execute(query, param_list) as cursor:
                rows = await cursor.fetchall()
                if cursor.description:
                    col_names = [desc[0] for desc in cursor.description]
                    return [dict(zip(col_names, row)) for row in rows]
                return []
        else:
            async with self._conn.execute(query) as cursor:
                rows = await cursor.fetchall()
                if cursor.description:
                    col_names = [desc[0] for desc in cursor.description]
                    return [dict(zip(col_names, row)) for row in rows]
                return []

    # -- CRUD operations --

    async def create_record(
        self, entity_name: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Insert a new record and return it."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        columns = list(data.keys())
        placeholders = ["?" for _ in columns]
        col_list = ", ".join(f'"{c}"' for c in columns)

        async with self._conn.execute(
            f'INSERT INTO "{entity_name}" ({col_list}) '
            f'VALUES ({", ".join(placeholders)})',
            list(data.values()),
        ) as cursor:
            last_id = cursor.lastrowid

        await self._conn.commit()

        # Fetch the inserted record
        if last_id:
            pk_col, _ = await self._get_pk_info(entity_name)
            record = await self.get_record(entity_name, str(last_id))
            if record:
                return record

        # Fallback: return input data
        return data

    async def update_record(
        self, entity_name: str, record_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Update an existing record and return it."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        set_clauses = [f'"{k}" = ?' for k in data]
        values = list(data.values()) + [typed_id]

        await self._conn.execute(
            f'UPDATE "{entity_name}" SET {", ".join(set_clauses)} '
            f'WHERE "{pk_col}" = ?',
            values,
        )
        await self._conn.commit()

        record = await self.get_record(entity_name, record_id)
        return record or data

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        """Delete a record and return True if successful."""
        if not self._conn:
            raise RuntimeError("Not connected. Call connect() first.")

        pk_col, pk_type = await self._get_pk_info(entity_name)
        typed_id = self._convert_pk_value(record_id, pk_type)

        cursor = await self._conn.execute(
            f'DELETE FROM "{entity_name}" WHERE "{pk_col}" = ?',
            [typed_id],
        )
        await self._conn.commit()
        return cursor.rowcount == 1
