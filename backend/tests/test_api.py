from fastapi.testclient import TestClient

from gde.main import app


client = TestClient(app)


def test_health_check():
    """Test the health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "2.0"


def test_adapters_list():
    """Test listing available adapters."""
    response = client.get("/api/v2/adapters")
    assert response.status_code == 200
    adapters = response.json()
    assert isinstance(adapters, list)
    assert "postgresql" in adapters
