"""Common pagination schemas and dependencies."""

from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field


T = TypeVar("T")


class PaginationParams(BaseModel):
    """Pagination, sorting, and filtering parameters.

    skip: number of items to skip.
    limit: maximum number of items to return.
    sort_by: field to sort by (endpoint-specific).
    sort_order: "asc" or "desc".
    """
    model_config = ConfigDict(extra="forbid")

    skip: int = Field(default=0, ge=0, le=10000)

    limit: int = Field(default=50, ge=1, le=100)
    sort_by: str | None = None
    sort_order: str = "asc"


class PaginatedResponse(BaseModel, Generic[T]):
    """A paginated response envelope.

    total: total number of items matching the query.
    skip: number of items skipped.
    limit: maximum items per page.
    items: the page of items.
    """
    model_config = ConfigDict(extra="forbid")

    total: int
    skip: int
    limit: int
    items: list[T]