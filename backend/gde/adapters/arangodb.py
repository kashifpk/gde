"""
ArangoDB adapter using python-arango.

Uses AQL as the native query language. python-arango is sync-only,
so all calls are wrapped with asyncio.to_thread() to stay non-blocking.
"""

import asyncio
from typing import Any

from arango import ArangoClient
from arango.database import StandardDatabase

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData

# Mapping from Python types to schema type names
_TYPE_MAP = {
    str: "STRING",
    int: "INTEGER",
    float: "FLOAT",
    bool: "BOOLEAN",
    list: "JSON",
    dict: "JSON",
}


def _collection_from_handle(handle: Any) -> str | None:
    """Extract the collection name from an Arango document handle.

    Arango edge docs store endpoints as `<collection>/<key>` strings in
    `_from` / `_to`. Returns None for anything that doesn't match that
    shape (empty value, missing slash, non-string).

    Heterogeneous edge collections (edges that legitimately span multiple
    vertex collections) will surface only the sampled endpoint's collection.
    Treat the value as a hint rather than ground truth.
    """
    if not isinstance(handle, str) or "/" not in handle:
        return None
    collection, _, _ = handle.partition("/")
    return collection or None


class ArangoDBAdapter(DatabaseAdapter):
    """ArangoDB adapter using python-arango with async wrappers."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 8529,
        database: str = "_system",
        username: str = "root",
        password: str = "",
    ):
        self.host = host
        self.port = port
        self.database = database
        self.username = username
        self.password = password
        self._client: ArangoClient | None = None
        self._db: StandardDatabase | None = None

    def _url(self) -> str:
        return f"http://{self.host}:{self.port}"

    # -- Connection lifecycle --

    async def connect(self) -> None:
        def _connect() -> None:
            self._client = ArangoClient(hosts=self._url())
            self._db = self._client.db(
                self.database, username=self.username, password=self.password
            )

        await asyncio.to_thread(_connect)

    async def disconnect(self) -> None:
        def _disconnect() -> None:
            if self._client:
                self._client.close()
                self._client = None
                self._db = None

        await asyncio.to_thread(_disconnect)

    async def health_check(self) -> bool:
        if not self._db:
            return False

        def _check() -> bool:
            try:
                self._db.version()  # type: ignore[union-attr]
                return True
            except Exception:
                return False

        return await asyncio.to_thread(_check)

    # -- Discovery --

    async def list_entities(self) -> list[str]:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _list() -> list[str]:
            cols = self._db.collections()  # type: ignore[union-attr]
            return sorted(c["name"] for c in cols if not c["system"])

        return await asyncio.to_thread(_list)

    # -- Structure --

    async def get_structure(self, entity_name: str) -> EntityStructure:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _structure() -> EntityStructure:
            db = self._db  # type: ignore[union-attr]
            col = db.collection(entity_name)
            props = col.properties()

            # Collection type: 2 = document, 3 = edge
            is_edge = props.get("type") == 3
            entity_type = "edge" if is_edge else "collection"

            # Infer fields from a sample document
            fields: list[dict[str, Any]] = []
            sampled_source: str | None = None
            sampled_target: str | None = None
            cursor = db.aql.execute(
                "FOR doc IN @@col LIMIT 1 RETURN doc",
                bind_vars={"@col": entity_name},
            )
            docs = list(cursor)
            if docs:
                sample = docs[0]
                for key, value in sample.items():
                    if key.startswith("_"):
                        continue  # skip internal fields like _id, _key, _rev
                    fields.append(
                        {
                            "name": key,
                            "type": _TYPE_MAP.get(type(value), "STRING"),
                            "nullable": True,
                        }
                    )
                if is_edge:
                    sampled_source = _collection_from_handle(sample.get("_from"))
                    sampled_target = _collection_from_handle(sample.get("_to"))

            # Always include _key as primary key field
            fields.insert(
                0, {"name": "_key", "type": "STRING", "nullable": False}
            )

            return EntityStructure(
                name=entity_name,
                entity_type=entity_type,
                fields=fields,
                primary_key="_key",
                source_entity=sampled_source if is_edge else None,
                target_entity=sampled_target if is_edge else None,
            )

        return await asyncio.to_thread(_structure)

    # -- Data --

    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> EntityData:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _data() -> EntityData:
            db = self._db  # type: ignore[union-attr]
            bind_vars: dict[str, Any] = {
                "@col": entity_name,
                "offset": offset,
                "limit": limit,
            }

            filter_clause = ""
            if filters:
                conditions = []
                for i, (key, value) in enumerate(filters.items()):
                    param = f"fv{i}"
                    conditions.append(f"doc.`{key}` == @{param}")
                    bind_vars[param] = value
                filter_clause = "FILTER " + " AND ".join(conditions)

            query = (
                f"FOR doc IN @@col {filter_clause} "
                f"LIMIT @offset, @limit RETURN doc"
            )
            cursor = db.aql.execute(query, bind_vars=bind_vars, full_count=True)
            records = list(cursor)
            total = cursor.statistics().get("fullCount")  # type: ignore[union-attr]

            # Normalize records: expose _key as top-level, remove _id/_rev
            clean = []
            for rec in records:
                doc = {k: v for k, v in rec.items() if k != "_id" and k != "_rev"}
                clean.append(doc)

            return EntityData(
                entity_name=entity_name,
                records=clean,
                total_count=total,
                offset=offset,
                limit=limit,
            )

        return await asyncio.to_thread(_data)

    async def get_record(
        self, entity_name: str, record_id: str
    ) -> dict[str, Any] | None:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _get() -> dict[str, Any] | None:
            db = self._db  # type: ignore[union-attr]
            col = db.collection(entity_name)
            try:
                doc = col.get(record_id)
            except Exception:
                return None
            if doc is None:
                return None
            return {k: v for k, v in doc.items() if k != "_id" and k != "_rev"}

        return await asyncio.to_thread(_get)

    # -- Links --

    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,
        direction: str = "both",
    ) -> LinkedData:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _links() -> LinkedData:
            db = self._db  # type: ignore[union-attr]
            full_id = f"{entity_name}/{record_id}"
            links: list[dict[str, Any]] = []

            # Find edge collections
            edge_cols = [
                c["name"]
                for c in db.collections()
                if not c["system"] and c["type"] == 3
            ]

            if link_entity:
                edge_cols = [c for c in edge_cols if c == link_entity]

            direction_keyword = {
                "outbound": "OUTBOUND",
                "inbound": "INBOUND",
                "both": "ANY",
            }.get(direction, "ANY")

            for edge_col in edge_cols:
                query = (
                    f"FOR v, e IN 1..1 {direction_keyword} @start_id "
                    f"@@edge_col RETURN {{vertex: v, edge: e}}"
                )
                try:
                    cursor = db.aql.execute(
                        query,
                        bind_vars={
                            "start_id": full_id,
                            "@edge_col": edge_col,
                        },
                    )
                    results = list(cursor)
                except Exception:
                    continue

                if not results:
                    continue

                for item in results:
                    vertex = item["vertex"]
                    edge = item["edge"]
                    if not vertex:
                        continue

                    # Determine direction of this specific edge
                    edge_dir = "outbound" if edge.get("_from") == full_id else "inbound"
                    target_col = vertex["_id"].split("/")[0]

                    clean_vertex = {
                        k: v
                        for k, v in vertex.items()
                        if k != "_id" and k != "_rev"
                    }

                    links.append(
                        {
                            "entity": target_col,
                            "relationship": edge_col,
                            "direction": edge_dir,
                            "records": [clean_vertex],
                        }
                    )

            return LinkedData(source_id=record_id, links=links)

        return await asyncio.to_thread(_links)

    # -- Native queries --

    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _execute() -> list[dict]:
            db = self._db  # type: ignore[union-attr]
            cursor = db.aql.execute(query, bind_vars=params or {})
            results = list(cursor)
            # Normalize: if results are dicts, clean internal fields
            clean = []
            for item in results:
                if isinstance(item, dict):
                    clean.append(
                        {k: v for k, v in item.items() if k not in ("_id", "_rev")}
                    )
                else:
                    clean.append({"result": item})
            return clean

        return await asyncio.to_thread(_execute)

    # -- CRUD --

    async def create_record(
        self, entity_name: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _create() -> dict[str, Any]:
            db = self._db  # type: ignore[union-attr]
            col = db.collection(entity_name)
            result = col.insert(data, return_new=True)
            doc = result.get("new", data)
            return {k: v for k, v in doc.items() if k != "_id" and k != "_rev"}

        return await asyncio.to_thread(_create)

    async def update_record(
        self, entity_name: str, record_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _update() -> dict[str, Any]:
            db = self._db  # type: ignore[union-attr]
            col = db.collection(entity_name)
            update_data = {"_key": record_id, **data}
            result = col.update(update_data, return_new=True)
            doc = result.get("new", update_data)
            return {k: v for k, v in doc.items() if k != "_id" and k != "_rev"}

        return await asyncio.to_thread(_update)

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        if not self._db:
            raise RuntimeError("Not connected. Call connect() first.")

        def _delete() -> bool:
            db = self._db  # type: ignore[union-attr]
            col = db.collection(entity_name)
            try:
                col.delete(record_id)
                return True
            except Exception:
                return False

        return await asyncio.to_thread(_delete)
