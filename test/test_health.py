import asyncio
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.api.v1 import health as health_module
from app.main import app

client = TestClient(app)
client.__enter__()

BEARER = {"Authorization": "Bearer test-token"}


def _get_item(response):
    assert response.status_code == 200
    payload = response.json()
    assert payload["code"] == 200
    assert payload["msg"] == "获取成功"
    assert len(payload["data"]) == 1
    return payload["data"][0]


def _dependencies(item):
    return {dependency["name"]: dependency for dependency in item["dependencies"]}


def test_health_requires_bearer():
    response = client.get("/api/agent/health")
    assert response.status_code == 401


def test_health_all_up():
    with patch.object(health_module, "_check_db", new=AsyncMock(return_value=("UP", health_module.DB_UP_DETAIL))):
        response = client.get("/api/agent/health", headers=BEARER)

    item = _get_item(response)
    assert item["serviceId"] == "ai-agent-service"
    assert item["serviceName"] == "AI Agent服务"
    assert item["version"] == "0.1.1"
    assert item["status"] == "online"

    dependencies = _dependencies(item)
    assert dependencies["db"]["status"] == "UP"
    assert dependencies["agent"]["status"] == "UP"
    assert dependencies["tools"]["status"] == "UP"

    runtime = item["runtime"]
    assert isinstance(runtime["uptimeMillis"], int)
    assert isinstance(runtime["heapUsedMb"], int)
    assert isinstance(runtime["heapMaxMb"], int)
    assert isinstance(runtime["threadCount"], int)
    assert isinstance(runtime["cpuUsage"], float)


def test_health_db_down_stays_200():
    with patch.object(health_module, "_check_db", new=AsyncMock(return_value=("DOWN", "{error=ConnectionError}"))):
        response = client.get("/api/agent/health", headers=BEARER)

    item = _get_item(response)
    assert item["status"] == "offline"

    dependencies = _dependencies(item)
    assert dependencies["db"]["status"] == "DOWN"
    assert dependencies["agent"]["status"] == "UP"
    assert dependencies["tools"]["status"] == "UP"


def test_health_agent_down_stays_200():
    with patch.object(health_module, "_check_db", new=AsyncMock(return_value=("UP", ""))):
        with patch.object(health_module, "_check_agent", return_value=("DOWN", "{initialized=false}")):
            response = client.get("/api/agent/health", headers=BEARER)

    item = _get_item(response)
    assert item["status"] == "offline"
    assert _dependencies(item)["agent"]["status"] == "DOWN"


def test_health_tools_down_stays_200():
    with patch.object(health_module, "_check_db", new=AsyncMock(return_value=("UP", ""))):
        with patch.object(health_module, "_check_tools", return_value=("DOWN", "{count=0}")):
            response = client.get("/api/agent/health", headers=BEARER)

    item = _get_item(response)
    assert item["status"] == "offline"
    assert _dependencies(item)["tools"]["status"] == "DOWN"


def test_db_check_hides_error_details():
    class BrokenEngine:
        def connect(self):
            raise RuntimeError("secret password=super-secret")

    with patch.object(health_module, "engine", new=BrokenEngine()):
        status, detail = asyncio.run(health_module._check_db())

    assert status == "DOWN"
    assert detail == "{error=RuntimeError}"
    assert "password" not in detail
    assert "super-secret" not in detail


if __name__ == "__main__":
    try:
        test_health_requires_bearer()
        test_health_all_up()
        test_health_db_down_stays_200()
        test_health_agent_down_stays_200()
        test_health_tools_down_stays_200()
        test_db_check_hides_error_details()
        print("health tests passed")
    finally:
        client.__exit__(None, None, None)
