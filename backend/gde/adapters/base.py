"""
Abstract base class for database adapters.

Each adapter uses its native query language (SQL, AQL, Cypher, etc.)
and exposes a minimal interface for structure, data, and links.
"""

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class EntityStructure(BaseModel):
    """Schema/structure of an entity (table, collection, vertex label, etc.)"""

    name: str
    entity_type: str  # "table", "vertex", "edge", "collection", etc.
    fields: list[dict[str, Any]]  # [{name, type, nullable, default, ...}]
    primary_key: str | list[str] | None = None
    # For edges/relationships. These name the *entity type* the edge connects to
    # — the vertex label (AGE), document collection (Arango), or referenced
    # table (SQL foreign key). NOT a field name on the edge itself, and NOT a
    # specific record id. When the adapter can't determine the linked entity
    # (e.g. an empty edge collection on first inspection), these are None.
    source_entity: str | None = None
    target_entity: str | None = None


class EntityData(BaseModel):
    """Data from an entity with pagination info."""

    entity_name: str
    records: list[dict[str, Any]]
    total_count: int | None = None  # None if unknown/expensive to compute
    offset: int = 0
    limit: int = 100


class LinkedData(BaseModel):
    """Linked/related data for a specific record."""

    source_id: str
    links: list[dict[str, Any]]  # [{entity, relationship, direction, records}]


class DatabaseAdapter(ABC):
    """
    Abstract base class for database adapters.

    Each adapter uses its native query language (SQL, AQL, Cypher, etc.)
    and exposes a minimal interface for structure, data, and links.

    Design Philosophy:
    - Native query languages: No query abstraction layer
    - Three core operations: Structure, Data, and Links
    - CRUD is optional: Write operations raise NotImplementedError by default
    """

    # -- Connection lifecycle --

    @abstractmethod
    async def connect(self) -> None:
        """Establish connection to the database."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close database connection."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if connection is healthy."""
        pass

    # -- Discovery --

    @abstractmethod
    async def list_entities(self) -> list[str]:
        """List all entities (tables, collections, vertex labels, etc.)."""
        pass

    # -- Structure --

    @abstractmethod
    async def get_structure(self, entity_name: str) -> EntityStructure:
        """Get the structure/schema of an entity."""
        pass

    # -- Data --

    @abstractmethod
    async def get_data(
        self,
        entity_name: str,
        limit: int = 100,
        offset: int = 0,
        filters: dict[str, Any] | None = None,
    ) -> EntityData:
        """Get data from an entity with optional filtering."""
        pass

    @abstractmethod
    async def get_record(
        self, entity_name: str, record_id: str
    ) -> dict[str, Any] | None:
        """Get a single record by its ID/key."""
        pass

    # -- Links --

    @abstractmethod
    async def get_linked_data(
        self,
        entity_name: str,
        record_id: str,
        link_entity: str | None = None,  # Filter to specific related entity
        direction: str = "both",  # "outbound", "inbound", "both"
    ) -> LinkedData:
        """Get linked/related data for a record (edges, foreign keys, etc.)."""
        pass

    # -- Native queries --

    @abstractmethod
    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        """Execute a native query (SQL, AQL, Cypher, etc.)."""
        pass

    # -- CRUD (optional, default raises NotImplementedError) --

    async def create_record(
        self, entity_name: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Create a new record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")

    async def update_record(
        self, entity_name: str, record_id: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Update a record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")

    async def delete_record(self, entity_name: str, record_id: str) -> bool:
        """Delete a record. Override if adapter supports writes."""
        raise NotImplementedError("This adapter is read-only")
