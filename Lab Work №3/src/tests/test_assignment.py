import os
import tempfile
from pathlib import Path
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "test.db")
from fastapi.testclient import TestClient
from src.main import app

def test_assignment():
    with TestClient(app) as client:
        data = dict(material_id=1, warehouse_id=1, vehicle_id=1)
        assert client.post("/slots/1/assign", json=data).json()["status"] == "planned"
        assert client.post("/slots/1/assign", json=data).status_code == 409
        response = client.post("/slots/2/assign", json=data)
        assert response.status_code == 409
        assert response.json()["detail"]["reason_code"] == "VEHICLE_BUSY"
        assert client.post("/slots/999/assign", json=data).status_code == 404
