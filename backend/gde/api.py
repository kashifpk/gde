"""
Minimal API for GDE 2.0.

The backend now primarily serves the database adapters API.
Graph data is stored client-side in JSON files.
"""

import logging

from fastapi import APIRouter

log = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "version": "2.0"}
