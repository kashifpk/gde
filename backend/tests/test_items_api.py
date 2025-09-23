from fastapi.testclient import TestClient
from gde.main import app

from .fixtures import sample_node  # noqa: F401

client = TestClient(app)

def test_item_get(sample_node):  # noqa: F811
    api_path = '/api/items/' + sample_node.id_
    response = client.get(api_path)

    assert response.status_code == 200


def test_item_not_found():
    api_path = '/api/items/non-existent-collection/non-existent-item'
    response = client.get(api_path)

    assert response.status_code == 404
