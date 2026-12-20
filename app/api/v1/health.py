import asyncio
import importlib.metadata
import platform
import threading
import time
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import psutil
from fastapi import APIRouter, Request
from sqlalchemy import text

from app.api.token import get_bearer_token
from app.db._database import engine
from app.schemas.health import (
    DependencyHealthVO,
    HealthEnvelope,
    MicroserviceStatusVO,
    RuntimeInfoVO,
)

router = APIRouter(prefix="/api/agent", tags=["health"])

DB_UP_DETAIL = "{database=MySQL, validationQuery=SELECT 1}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _service_version() -> str:
    try:
        return importlib.metadata.version("agenttools")
    except importlib.metadata.PackageNotFoundError:
        try:
            pyproject = tomllib.loads((Path(__file__).resolve().parents[3] / "pyproject.toml").read_text())
            return pyproject["project"]["version"]
        except Exception:
            return "unknown"


def _endpoint_and_port(request: Request) -> tuple[str, int]:
    endpoint = str(request.base_url).rstrip("/")
    port = request.url.port or (443 if request.url.scheme == "https" else 80)
    return endpoint, port


async def _check_db() -> tuple[str, str]:
    async def _ping() -> None:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

    try:
        await asyncio.wait_for(_ping(), timeout=3)
    except Exception as exc:
        return "DOWN", f"{{error={type(exc).__name__}}}"
    return "UP", DB_UP_DETAIL


def _check_agent(request: Request) -> tuple[str, str]:
    agent = getattr(request.app.state, "agent", None)
    if agent is None or getattr(agent, "llm", None) is None or getattr(agent, "tool_registry", None) is None:
        return "DOWN", "{initialized=false}"
    return "UP", "{initialized=true}"


def _check_tools(request: Request) -> tuple[str, str]:
    agent = getattr(request.app.state, "agent", None)
    registry = getattr(agent, "tool_registry", None)
    if registry is None:
        return "DOWN", "{error=registry_missing}"

    try:
        names = registry.get_names()
    except Exception as exc:
        return "DOWN", f"{{error={type(exc).__name__}}}"

    if not names:
        return "DOWN", "{count=0}"
    return "UP", f"{{count={len(names)}}}"


def _runtime_info(request: Request) -> RuntimeInfoVO:
    started_at = getattr(request.app.state, "started_at", _utc_now())
    started_monotonic = getattr(request.app.state, "started_monotonic", time.monotonic())
    uptime_millis = max(0, int((time.monotonic() - started_monotonic) * 1000))

    process = psutil.Process()
    heap_used_mb = int(process.memory_info().rss / (1024 * 1024))
    heap_max_mb = int(psutil.virtual_memory().total / (1024 * 1024))

    return RuntimeInfoVO(
        started_at=started_at,
        uptime_millis=uptime_millis,
        java_version=platform.python_version(),
        heap_used_mb=heap_used_mb,
        heap_max_mb=heap_max_mb,
        thread_count=threading.active_count(),
        cpu_usage=process.cpu_percent(interval=0.1),
    )


@router.get("/health", response_model=HealthEnvelope)
async def health(request: Request):
    get_bearer_token(request)
    start = time.perf_counter()

    db_status, db_detail = await _check_db()
    agent_status, agent_detail = _check_agent(request)
    tools_status, tools_detail = _check_tools(request)
    runtime = _runtime_info(request)
    latency_ms = int((time.perf_counter() - start) * 1000)

    dependencies = [
        DependencyHealthVO(name="db", status=db_status, detail=db_detail),
        DependencyHealthVO(name="agent", status=agent_status, detail=agent_detail),
        DependencyHealthVO(name="tools", status=tools_status, detail=tools_detail),
    ]
    status = "online" if all(dependency.status == "UP" for dependency in dependencies) else "offline"
    endpoint, port = _endpoint_and_port(request)

    return HealthEnvelope(
        code=200,
        msg="获取成功",
        data=[
            MicroserviceStatusVO(
                service_id="ai-agent-service",
                service_name="AI Agent服务",
                version=_service_version(),
                endpoint=endpoint,
                port=port,
                status=status,
                latency_ms=latency_ms,
                last_checked_at=_utc_now(),
                runtime=runtime,
                dependencies=dependencies,
            )
        ],
    )
