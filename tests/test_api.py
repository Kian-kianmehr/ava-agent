from fastapi.testclient import TestClient
from app.main import app
def test_health_capabilities():
 client=TestClient(app); assert client.get("/health").json()["status"]=="ok"; assert client.get("/v1/capabilities").json()["durable_jobs"] is False
def test_request_validation():
 assert TestClient(app).post("/v1/jobs",json={"topic":"x","duration_minutes":999}).status_code==422
