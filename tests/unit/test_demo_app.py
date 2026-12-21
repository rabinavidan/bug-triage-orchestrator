import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "demo-app"))
from app.main import app  # noqa: E402

client = TestClient(app)


def setup_function():
    client.post("/__faults/reset")


def test_pricing_ok_by_default():
    assert client.get("/api/pricing").status_code == 200


def test_pricing_fault_returns_500():
    client.post("/__faults", json={"pricing_500": True})
    assert client.get("/api/pricing").status_code == 500


def test_cart_empty_fault():
    client.post("/__faults", json={"cart_empty": True})
    assert client.get("/api/cart").json() == {"items": []}


def test_reset_turns_all_faults_off():
    client.post("/__faults", json={"pricing_500": True, "cart_empty": True})
    assert not any(client.post("/__faults/reset").json().values())
