"""Tests for pure helpers in the ArangoDB adapter."""

import pytest

from gde.adapters.arangodb import _collection_from_handle


@pytest.mark.parametrize(
    "handle, expected",
    [
        ("users/42", "users"),
        ("posts/abc-123", "posts"),
        ("graph_vertices/xyz/nested", "graph_vertices"),  # partition: first slash wins
    ],
)
def test_collection_from_handle_happy(handle: str, expected: str) -> None:
    assert _collection_from_handle(handle) == expected


@pytest.mark.parametrize(
    "handle",
    [None, "", "no-slash", 42, [], {}, "/no-collection"],
)
def test_collection_from_handle_rejects_malformed(handle: object) -> None:
    assert _collection_from_handle(handle) is None
