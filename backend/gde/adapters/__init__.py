"""
GDE Database Adapters

Provides a unified interface for connecting to different database backends.
Each adapter uses its native query language (SQL, AQL, Cypher, etc.).
"""

from typing import Type

from .base import DatabaseAdapter, EntityData, EntityStructure, LinkedData
from .postgresql import PostgreSQLAdapter
from .sqlite import SQLiteAdapter

# Registry of available adapters
ADAPTERS: dict[str, Type[DatabaseAdapter]] = {
    "postgresql": PostgreSQLAdapter,
    "sqlite": SQLiteAdapter,
    # "arangodb": ArangoDBAdapter,  # TODO
    # "age": AGEAdapter,  # TODO
}


def get_adapter_class(adapter_type: str) -> Type[DatabaseAdapter]:
    """Get an adapter class by type name."""
    if adapter_type not in ADAPTERS:
        available = list(ADAPTERS.keys())
        raise ValueError(f"Unknown adapter: {adapter_type}. Available: {available}")
    return ADAPTERS[adapter_type]


def list_available_adapters() -> list[str]:
    """List all registered adapter types."""
    return list(ADAPTERS.keys())


__all__ = [
    "DatabaseAdapter",
    "EntityData",
    "EntityStructure",
    "LinkedData",
    "PostgreSQLAdapter",
    "SQLiteAdapter",
    "get_adapter_class",
    "list_available_adapters",
    "ADAPTERS",
]
