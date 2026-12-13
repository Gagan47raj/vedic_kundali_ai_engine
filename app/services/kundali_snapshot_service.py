"""Kundali snapshot service.

Calculates a profile's natal data ONCE (using the existing deterministic
services), stores it in MongoDB, and serves it back to the AI engine.

- refresh():      recalculate and overwrite (the "Refresh" button).
- get_or_build(): read the stored snapshot; build it automatically if it
                  is missing, was produced by an older schema, or the
                  birth details changed since it was stored.

Transits are NOT stored: they depend on "today", not on the birth data.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import ValidationError

from app.repositories.kundali_repo import KundaliSnapshotRepository
from app.schemas.ashtakavarga import SarvashtakavargaResponse
from app.schemas.avastha import AvasthaResponse
from app.schemas.bhavabala import BhavabalaResponse
from app.schemas.chart import D1ChartResponse
from app.schemas.dasha import (
    ActiveDashaResponse,
    DashaPeriodResponse,
    DashaTreeResponse,
)
from app.schemas.divisional import DivisionalChartResponse
from app.schemas.doshas import DoshasResponse
from app.schemas.panchanga import PanchangaResponse
from app.schemas.profile import ProfileResponse
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse
from app.schemas.yogas import YogasResponse
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService

logger = logging.getLogger(__name__)

# Bump this whenever the stored structure or any response schema changes.
# Older snapshots are then rebuilt automatically on next use.
SNAPSHOT_SCHEMA_VERSION = "1"

# Divisional charts the AI planner uses today (marriage -> D9, career -> D10).
STORED_DIVISIONAL_CHARTS: tuple[str, ...] = ("D9", "D10")


def birth_fingerprint(profile: ProfileResponse) -> str:
    """Hash of every field that changes the calculated chart."""
    raw = "|".join(
        [
            profile.utc_birth_datetime.isoformat(),
            f"{profile.latitude:.6f}",
            f"{profile.longitude:.6f}",
            profile.timezone,
        ]
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


@dataclass
class KundaliSnapshot:
    """Validated, typed view of a stored snapshot."""

    profile_id: str
    calculated_at: datetime
    d1: D1ChartResponse
    divisional: dict[str, DivisionalChartResponse]
    shadbala: ShadbalaResponse
    bhavabala: BhavabalaResponse
    vimsopaka_bala: VimsopakaBalaResponse
    avastha: AvasthaResponse
    panchanga: PanchangaResponse
    ashtakavarga: SarvashtakavargaResponse
    yogas: YogasResponse
    doshas: DoshasResponse
    dasha_tree: DashaTreeResponse

    def active_dasha(self, at: datetime) -> ActiveDashaResponse | None:
        """Active Maha/Antar/Pratyantar dasha at `at`, from stored data."""
        for md in self.dasha_tree.mahadashas:
            if not (md.start_date <= at < md.end_date):
                continue
            for ad in md.antardashas:
                if not (ad.start_date <= at < ad.end_date):
                    continue
                for pd in ad.pratyantardashas:
                    if pd.start_date <= at < pd.end_date:
                        return ActiveDashaResponse(
                            profile_id=self.profile_id,
                            query_datetime=at,
                            mahadasha=DashaPeriodResponse(
                                lord=md.lord,
                                start_date=md.start_date,
                                end_date=md.end_date,
                                duration_years=md.duration_years,
                                is_balance=md.is_balance,
                            ),
                            antardasha=DashaPeriodResponse(
                                lord=ad.lord,
                                start_date=ad.start_date,
                                end_date=ad.end_date,
                                duration_years=ad.duration_years,
                                is_balance=ad.is_balance,
                            ),
                            pratyantardasha=DashaPeriodResponse(
                                lord=pd.lord,
                                start_date=pd.start_date,
                                end_date=pd.end_date,
                                duration_years=pd.duration_years,
                                is_balance=False,
                            ),
                        )
        return None


class SnapshotCalculationError(RuntimeError):
    """A component could not be calculated for this profile."""


class KundaliSnapshotService:
    def __init__(
        self,
        *,
        repo: KundaliSnapshotRepository,
        profile_service: ProfileService,
        chart_service: ChartService,
        dasha_service: DashaService,
    ) -> None:
        self._repo = repo
        self._profiles = profile_service
        self._charts = chart_service
        self._dasha = dasha_service

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def refresh(
        self, *, profile_id: str, user_id: str
    ) -> KundaliSnapshot | None:
        """Recalculate everything and overwrite the stored snapshot.

        Returns None if the profile does not exist / is not owned by user.
        """
        profile = await self._profiles.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        kw = {"profile_id": profile_id, "user_id": user_id}

        async def need(name: str, coro):
            result = await coro
            if result is None:
                raise SnapshotCalculationError(
                    f"{name} could not be calculated for {profile_id}"
                )
            return result

        data: dict[str, Any] = {
            "d1": await need("d1", self._charts.get_d1_chart(**kw)),
            "shadbala": await need("shadbala", self._charts.get_shadbala(**kw)),
            "bhavabala": await need("bhavabala", self._charts.get_bhavabala(**kw)),
            "vimsopaka_bala": await need(
                "vimsopaka_bala", self._charts.get_vimsopaka_bala(**kw)
            ),
            "avastha": await need("avastha", self._charts.get_avastha(**kw)),
            "panchanga": await need("panchanga", self._charts.get_panchanga(**kw)),
            "ashtakavarga": await need(
                "ashtakavarga", self._charts.get_ashtakavarga_sav(**kw)
            ),
            "yogas": await need("yogas", self._charts.get_yogas(**kw)),
            "doshas": await need("doshas", self._charts.get_doshas(**kw)),
            "dasha_tree": await need(
                "dasha_tree", self._dasha.get_dasha_tree(cycles=1, **kw)
            ),
            "divisional": {
                ct: await need(
                    ct,
                    self._charts.get_divisional_chart(
                        chart_type=ct.lower(), **kw  # registry keys are lowercase
                    ),
                )
                for ct in STORED_DIVISIONAL_CHARTS
            },
        }

        # Pydantic models -> JSON-safe dicts (datetimes become ISO strings).
        serialised = {
            k: (
                {ct: m.model_dump(mode="json") for ct, m in v.items()}
                if isinstance(v, dict)
                else v.model_dump(mode="json")
            )
            for k, v in data.items()
        }

        doc = await self._repo.upsert(
            profile_id=profile_id,
            user_id=user_id,
            data=serialised,
            birth_fingerprint=birth_fingerprint(profile),
            schema_version=SNAPSHOT_SCHEMA_VERSION,
        )
        logger.info(
            "kundali snapshot refreshed",
            extra={"profile_id": profile_id, "user_id": user_id},
        )
        return self._parse(doc)

    async def get_or_build(
        self, *, profile_id: str, user_id: str
    ) -> KundaliSnapshot | None:
        """Return the stored snapshot, rebuilding it only if needed."""
        profile = await self._profiles.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        doc = await self._repo.find(profile_id=profile_id, user_id=user_id)
        if (
            doc is not None
            and doc.get("schema_version") == SNAPSHOT_SCHEMA_VERSION
            and doc.get("birth_fingerprint") == birth_fingerprint(profile)
        ):
            try:
                return self._parse(doc)
            except ValidationError:
                logger.warning(
                    "stored kundali snapshot failed validation; rebuilding",
                    extra={"profile_id": profile_id},
                )
        return await self.refresh(profile_id=profile_id, user_id=user_id)

    async def status(
        self, *, profile_id: str, user_id: str
    ) -> dict[str, Any] | None:
        """Light-weight info for the frontend (no chart payload)."""
        profile = await self._profiles.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None
        doc = await self._repo.find(profile_id=profile_id, user_id=user_id)
        if doc is None:
            return {"exists": False, "is_stale": True, "calculated_at": None}
        stale = (
            doc.get("schema_version") != SNAPSHOT_SCHEMA_VERSION
            or doc.get("birth_fingerprint") != birth_fingerprint(profile)
        )
        return {
            "exists": True,
            "is_stale": stale,
            "calculated_at": doc["calculated_at"],
        }

    async def delete(self, *, profile_id: str, user_id: str) -> bool:
        return await self._repo.delete(profile_id=profile_id, user_id=user_id)

    # ------------------------------------------------------------------

    @staticmethod
    def _parse(doc: dict[str, Any]) -> KundaliSnapshot:
        d = doc["data"]
        return KundaliSnapshot(
            profile_id=doc["profile_id"],
            calculated_at=doc["calculated_at"],
            d1=D1ChartResponse.model_validate(d["d1"]),
            divisional={
                ct: DivisionalChartResponse.model_validate(v)
                for ct, v in d["divisional"].items()
            },
            shadbala=ShadbalaResponse.model_validate(d["shadbala"]),
            bhavabala=BhavabalaResponse.model_validate(d["bhavabala"]),
            vimsopaka_bala=VimsopakaBalaResponse.model_validate(
                d["vimsopaka_bala"]
            ),
            avastha=AvasthaResponse.model_validate(d["avastha"]),
            panchanga=PanchangaResponse.model_validate(d["panchanga"]),
            ashtakavarga=SarvashtakavargaResponse.model_validate(
                d["ashtakavarga"]
            ),
            yogas=YogasResponse.model_validate(d["yogas"]),
            doshas=DoshasResponse.model_validate(d["doshas"]),
            dasha_tree=DashaTreeResponse.model_validate(d["dasha_tree"]),
        )
