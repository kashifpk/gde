"""Pydantic schemas for GDE 2.0 API."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
