"""
API endpoints for database adapters.

Provides a unified REST API for connecting to and querying different
database backends through the adapter interface.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from . import DatabaseAdapter, get_adapter_class, list_available_adapters

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v2", tags=["adapters"])

# Active connections stored in memory
_connections: dict[str, DatabaseAdapter] = {}

# Directory for uploaded database files
UPLOAD_DIR = Path(os.environ.get("GDE_UPLOAD_DIR", "data/uploads"))

# Path for global types file
GLOBAL_TYPES_FILE = Path(os.environ.get("GDE_GLOBAL_TYPES_FILE", "data/global-types.json"))

# Path for saved connection configs (persisted across restarts)
CONNECTIONS_FILE = Path(os.environ.get("GDE_CONNECTIONS_FILE", "data/connections.json"))


class ConnectionConfig(BaseModel):
    """Configuration for creating a database connection."""

    name: str  # Connection display name (used as identifier)
    adapter: str  # Adapter type: "postgresql", "arangodb", etc.
    config: dict[str, Any]  # Adapter-specific configuration


class ConnectionInfo(BaseModel):
    """Information about an active connection."""

    name: str
    adapter: str
    healthy: bool


class QueryRequest(BaseModel):
    """Request body for executing native queries."""

    query: str
    params: dict[str, Any] | None = None


# -- Connection persistence --


def _read_saved_connections() -> list[dict[str, Any]]:
    """Read saved connection configs from JSON file."""
    if CONNECTIONS_FILE.is_file():
        try:
            return json.loads(CONNECTIONS_FILE.read_text())
        except (json.JSONDecodeError, OSError) as e:
            log.warning(f"Failed to read connections file: {e}")
    return []


def _write_saved_connections(configs: list[dict[str, Any]]) -> None:
    """Write connection configs to JSON file."""
    CONNECTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONNECTIONS_FILE.write_text(json.dumps(configs, indent=2))


def _save_connection_config(conn_config: ConnectionConfig) -> None:
    """Add a connection config to the saved file."""
    configs = _read_saved_connections()
    # Replace if same name exists, otherwise append
    configs = [c for c in configs if c["name"] != conn_config.name]
    configs.append(conn_config.model_dump())
    _write_saved_connections(configs)


def _remove_connection_config(name: str) -> None:
    """Remove a connection config from the saved file."""
    configs = _read_saved_connections()
    configs = [c for c in configs if c["name"] != name]
    _write_saved_connections(configs)


async def restore_saved_connections() -> None:
    """Reconnect all previously saved connections on startup."""
    configs = _read_saved_connections()
    if not configs:
        return

    log.info(f"Restoring {len(configs)} saved connection(s)...")
    for cfg in configs:
        name = cfg.get("name", "")
        adapter_type = cfg.get("adapter", "")
        config = cfg.get("config", {})

        if name in _connections:
            continue

        try:
            adapter_class = get_adapter_class(adapter_type)
            adapter = adapter_class(**config)
            await adapter.connect()
            if await adapter.health_check():
                _connections[name] = adapter
                log.info(f"  Restored connection '{name}' ({adapter_type})")
            else:
                await adapter.disconnect()
                log.warning(f"  Connection '{name}' restored but health check failed, skipping")
        except Exception as e:
            log.warning(f"  Failed to restore connection '{name}': {e}")


# -- Adapter discovery --


@router.get("/adapters")
async def get_adapters() -> list[str]:
    """List available adapter types."""
    return list_available_adapters()


# -- Global types --


class GlobalTypesData(BaseModel):
    """Global node and edge type definitions."""

    nodeTypes: list[dict[str, Any]] = []
    edgeTypes: list[dict[str, Any]] = []


def _read_global_types() -> dict[str, Any]:
    """Read global types from JSON file."""
    if GLOBAL_TYPES_FILE.is_file():
        try:
            return json.loads(GLOBAL_TYPES_FILE.read_text())
        except (json.JSONDecodeError, OSError) as e:
            log.warning(f"Failed to read global types file: {e}")
    return {"nodeTypes": [], "edgeTypes": []}


def _write_global_types(data: dict[str, Any]) -> None:
    """Write global types to JSON file."""
    GLOBAL_TYPES_FILE.parent.mkdir(parents=True, exist_ok=True)
    GLOBAL_TYPES_FILE.write_text(json.dumps(data, indent=2))


@router.get("/global-types")
async def get_global_types() -> GlobalTypesData:
    """Get global node and edge type definitions."""
    data = _read_global_types()
    return GlobalTypesData(**data)


@router.put("/global-types")
async def save_global_types(types: GlobalTypesData) -> dict[str, str]:
    """Save global node and edge type definitions."""
    _write_global_types(types.model_dump())
    log.info(
        f"Saved global types: {len(types.nodeTypes)} node types, "
        f"{len(types.edgeTypes)} edge types"
    )
    return {"status": "saved"}


# -- File upload --


@router.post("/upload-database")
async def upload_database(file: UploadFile) -> dict[str, str | int]:
    """
    Upload a database file (e.g. SQLite .db) to the server.

    Returns the server-side path to use in connection config.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Sanitize filename — keep only the basename
    safe_name = Path(file.filename).name
    if not safe_name:
        raise HTTPException(status_code=400, detail="Invalid filename")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / safe_name

    # Write uploaded file
    content = await file.read()
    dest.write_bytes(content)

    log.info(f"Uploaded database file: {dest} ({len(content)} bytes)")

    return {
        "path": str(dest.resolve()),
        "filename": safe_name,
        "size": len(content),
    }


# -- Connection management --


@router.post("/connections")
async def create_connection(conn_config: ConnectionConfig) -> dict[str, str]:
    """
    Create a new database connection.

    Example for PostgreSQL:
    ```json
    {
        "name": "my-postgres",
        "adapter": "postgresql",
        "config": {
            "host": "localhost",
            "port": 5432,
            "database": "mydb",
            "user": "postgres",
            "password": "secret",
            "schema": "public"
        }
    }
    ```
    """
    if conn_config.name in _connections:
        raise HTTPException(
            status_code=409, detail=f"Connection '{conn_config.name}' already exists"
        )

    try:
        adapter_class = get_adapter_class(conn_config.adapter)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        adapter = adapter_class(**conn_config.config)
        await adapter.connect()
    except Exception as e:
        log.exception(f"Failed to connect: {e}")
        raise HTTPException(status_code=500, detail=f"Connection failed: {e}")

    if not await adapter.health_check():
        await adapter.disconnect()
        raise HTTPException(status_code=500, detail="Connection health check failed")

    _connections[conn_config.name] = adapter
    _save_connection_config(conn_config)
    log.info(f"Created connection '{conn_config.name}' using {conn_config.adapter}")

    return {"status": "connected", "name": conn_config.name}


@router.get("/connections")
async def list_connections() -> list[ConnectionInfo]:
    """List all active connections with their health status."""
    result = []
    for name, adapter in _connections.items():
        # Determine adapter type from class name
        adapter_type = adapter.__class__.__name__.replace("Adapter", "").lower()
        healthy = await adapter.health_check()
        result.append(ConnectionInfo(name=name, adapter=adapter_type, healthy=healthy))
    return result


@router.delete("/connections/{name}")
async def close_connection(name: str, delete_file: bool = False) -> dict[str, str]:
    """
    Close and remove a database connection.

    For file-based adapters (e.g. SQLite), pass delete_file=true
    to also delete the uploaded database file from the server.
    """
    if name not in _connections:
        raise HTTPException(status_code=404, detail=f"Connection '{name}' not found")

    adapter = _connections[name]

    # Check if we should delete the database file
    file_deleted = False
    if delete_file and hasattr(adapter, "path"):
        db_path = Path(adapter.path)
        if db_path.is_file():
            await adapter.disconnect()
            db_path.unlink()
            file_deleted = True
            log.info(f"Deleted database file: {db_path}")

    if not file_deleted:
        await adapter.disconnect()

    del _connections[name]
    _remove_connection_config(name)
    log.info(f"Closed connection '{name}'")

    result = {"status": "disconnected", "name": name}
    if file_deleted:
        result["file_deleted"] = "true"
    return result


# -- Helper to get adapter --


def _get_adapter(name: str) -> DatabaseAdapter:
    """Get an adapter by connection name, raising 404 if not found."""
    if name not in _connections:
        raise HTTPException(status_code=404, detail=f"Connection '{name}' not found")
    return _connections[name]


# -- Entity discovery --


@router.get("/connections/{name}/entities")
async def get_entities(name: str) -> list[str]:
    """List all entities (tables, collections, etc.) in a connection."""
    adapter = _get_adapter(name)
    return await adapter.list_entities()


@router.get("/connections/{name}/entities/{entity}/structure")
async def get_entity_structure(name: str, entity: str):
    """Get the structure/schema of an entity."""
    adapter = _get_adapter(name)
    try:
        return await adapter.get_structure(entity)
    except Exception as e:
        log.exception(f"Failed to get structure for {entity}")
        raise HTTPException(status_code=500, detail=str(e))


# -- Data retrieval --


@router.get("/connections/{name}/entities/{entity}/data")
async def get_entity_data(
    name: str, entity: str, limit: int = 100, offset: int = 0
):
    """Get data from an entity with pagination."""
    adapter = _get_adapter(name)
    return await adapter.get_data(entity, limit=limit, offset=offset)


@router.get("/connections/{name}/entities/{entity}/records/{record_id}")
async def get_record(name: str, entity: str, record_id: str):
    """Get a single record by its ID/key."""
    adapter = _get_adapter(name)
    record = await adapter.get_record(entity, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


# -- Links/relationships --


@router.get("/connections/{name}/entities/{entity}/records/{record_id}/links")
async def get_record_links(
    name: str,
    entity: str,
    record_id: str,
    direction: str = "both",
    link_entity: str | None = None,
):
    """
    Get linked/related data for a record.

    Args:
        direction: "outbound", "inbound", or "both"
        link_entity: Optional filter to only show links to a specific entity
    """
    adapter = _get_adapter(name)
    return await adapter.get_linked_data(
        entity, record_id, link_entity=link_entity, direction=direction
    )


# -- Native queries --


@router.post("/connections/{name}/query")
async def execute_query(name: str, request: QueryRequest):
    """
    Execute a native query (SQL, AQL, Cypher, etc.).

    The query syntax depends on the database type.
    Named parameters use :param_name syntax and are passed in the params object.

    Example:
    ```json
    {
        "query": "SELECT * FROM users WHERE id = :user_id",
        "params": {"user_id": 123}
    }
    ```
    """
    adapter = _get_adapter(name)
    try:
        return await adapter.execute_query(request.query, request.params)
    except Exception as e:
        log.exception(f"Query execution failed")
        raise HTTPException(status_code=400, detail=f"Query failed: {e}")


# -- CRUD operations --


class RecordData(BaseModel):
    """Request body for creating/updating records."""

    data: dict[str, Any]


@router.post("/connections/{name}/entities/{entity}/records")
async def create_record(name: str, entity: str, record: RecordData):
    """Create a new record in an entity."""
    adapter = _get_adapter(name)
    try:
        return await adapter.create_record(entity, record.data)
    except NotImplementedError:
        raise HTTPException(status_code=501, detail="This adapter is read-only")
    except Exception as e:
        log.exception(f"Failed to create record")
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/connections/{name}/entities/{entity}/records/{record_id}")
async def update_record(name: str, entity: str, record_id: str, record: RecordData):
    """Update an existing record."""
    adapter = _get_adapter(name)
    try:
        result = await adapter.update_record(entity, record_id, record.data)
        if not result:
            raise HTTPException(status_code=404, detail="Record not found")
        return result
    except NotImplementedError:
        raise HTTPException(status_code=501, detail="This adapter is read-only")
    except HTTPException:
        raise
    except Exception as e:
        log.exception(f"Failed to update record")
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/connections/{name}/entities/{entity}/records/{record_id}")
async def delete_record(name: str, entity: str, record_id: str):
    """Delete a record."""
    adapter = _get_adapter(name)
    try:
        success = await adapter.delete_record(entity, record_id)
        if not success:
            raise HTTPException(status_code=404, detail="Record not found")
        return {"status": "deleted"}
    except NotImplementedError:
        raise HTTPException(status_code=501, detail="This adapter is read-only")
    except HTTPException:
        raise
    except Exception as e:
        log.exception(f"Failed to delete record")
        raise HTTPException(status_code=400, detail=str(e))
