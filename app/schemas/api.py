"""API-level schemas: root listing and error responses."""

from pydantic import BaseModel, ConfigDict


class EndpointInfo(BaseModel):
    """Information about a single API endpoint."""
    model_config = ConfigDict(extra="forbid")

    path: str
    method: str
    description: str
    tags: list[str]


class ApiRootResponse(BaseModel):
    """API root listing."""
    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    description: str
    endpoints: list[EndpointInfo]


class ErrorResponse(BaseModel):
    """Consistent error response for all endpoints."""
    model_config = ConfigDict(extra="forbid")

    error: dict