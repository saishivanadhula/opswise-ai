"""Runs the pump P-101 scenario from the project doc. Run with:  pytest -q"""
import os

os.environ["DATABASE_URL"] = "sqlite:///./test_opswise.db"  # separate test database

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def test_pump_scenario():
    # register machine + first configuration
    assert client.post("/machines", json={"id": "P-101", "name": "Cooling Pump", "machine_type": "pump"}).status_code == 201
    assert client.post("/machines", json={"id": "P-101", "name": "x", "machine_type": "pump"}).status_code == 409
    client.post("/machines/P-101/configurations", json={"revision": "R1", "details": "Cooling fan model X1"})

    # first incident, repaired successfully
    inc1 = client.post("/incidents", json={"machine_id": "P-101", "description": "Pump overheating", "severity": "high"}).json()
    assert inc1["config_revision"] == "R1"
    client.post(f"/incidents/{inc1['id']}/repairs", json={"root_cause": "Fan failure", "steps": "Replaced fan", "outcome": "worked"})
    assert client.get(f"/incidents/{inc1['id']}").json()["status"] == "resolved"

    # configuration changes
    client.post("/machines/P-101/configurations", json={"revision": "R2", "details": "Cooling fan model X2"})

    # same fault again -> analysis must warn about the changed configuration
    inc2 = client.post("/incidents", json={"machine_id": "P-101", "description": "Pump overheating again", "severity": "high"}).json()
    assert inc2["config_revision"] == "R2"
    result = client.post(f"/incidents/{inc2['id']}/analyze").json()
    assert result["past_repairs"][0]["config_changed"] is True
    assert result["needs_verification"] is True
    assert any("configuration changed" in w for w in result["warnings"])

    # technician feedback + validation
    assert client.post(f"/incidents/{inc2['id']}/feedback", json={"verdict": "correct"}).status_code == 422
    assert client.post(f"/incidents/{inc2['id']}/feedback", json={"verdict": "correct", "correction": "Coolant pump seal"}).status_code == 201

    summary = client.get("/dashboard/summary").json()
    assert summary["total_incidents"] == 2
    assert summary["recurring_faults"][0]["machine_id"] == "P-101"


def test_errors():
    assert client.get("/machines/NOPE").status_code == 404
    assert client.post("/incidents", json={"machine_id": "NOPE", "description": "something broke", "severity": "high"}).status_code == 404
    assert client.post("/incidents", json={"machine_id": "P-101", "description": "bad", "severity": "huge"}).status_code == 422
