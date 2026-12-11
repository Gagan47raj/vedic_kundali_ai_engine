"""Tests for pagination schemas and dependencies."""

import pytest
from pydantic import ValidationError

from app.schemas.pagination import PaginatedResponse, PaginationParams


class TestPaginationParams:
    def test_defaults(self) -> None:
        p = PaginationParams()
        assert p.skip == 0
        assert p.limit == 50
        assert p.sort_by is None
        assert p.sort_order == "asc"

    def test_custom_values(self) -> None:
        p = PaginationParams(skip=10, limit=25, sort_by="created_at", sort_order="desc")
        assert p.skip == 10
        assert p.limit == 25
        assert p.sort_by == "created_at"
        assert p.sort_order == "desc"


class TestPaginatedResponse:
    def test_structure(self) -> None:
        response = PaginatedResponse[int](
            total=100,
            skip=0,
            limit=50,
            items=[1, 2, 3],
        )
        assert response.total == 100
        assert response.skip == 0
        assert response.limit == 50
        assert response.items == [1, 2, 3]

    def test_empty_items(self) -> None:
        response = PaginatedResponse[int](
            total=0,
            skip=0,
            limit=50,
            items=[],
        )
        assert response.total == 0
        assert response.items == []