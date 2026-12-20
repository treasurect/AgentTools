from pydantic import BaseModel, ConfigDict, Field


class DependencyHealthVO(BaseModel):
    name: str
    status: str
    detail: str = ""


class RuntimeInfoVO(BaseModel):
    started_at: str = Field(alias="startedAt")
    uptime_millis: int = Field(alias="uptimeMillis")
    java_version: str = Field(alias="javaVersion")
    heap_used_mb: int = Field(alias="heapUsedMb")
    heap_max_mb: int = Field(alias="heapMaxMb")
    thread_count: int = Field(alias="threadCount")
    cpu_usage: float = Field(alias="cpuUsage")

    model_config = ConfigDict(populate_by_name=True)


class MicroserviceStatusVO(BaseModel):
    service_id: str = Field(alias="serviceId")
    service_name: str = Field(alias="serviceName")
    version: str
    endpoint: str
    port: int
    status: str
    latency_ms: int = Field(alias="latencyMs")
    last_checked_at: str = Field(alias="lastCheckedAt")
    runtime: RuntimeInfoVO
    dependencies: list[DependencyHealthVO]

    model_config = ConfigDict(populate_by_name=True)


class HealthEnvelope(BaseModel):
    code: int
    msg: str
    data: list[MicroserviceStatusVO]
