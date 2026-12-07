"""Client for the ClinicalTrials.gov API v2 (no key needed, about 50 requests/minute).

Docs: https://clinicaltrials.gov/data-api/api

Scope is set by `filter.advanced=AREA[Phase]PHASE3` (default Phase 3), which keeps a full pull to a
few tens of thousands of studies. Studies are read newest-update first, so an
incremental run stops as soon as it reaches the last watermark.
"""
from __future__ import annotations

import logging
import time
from datetime import date
from typing import Iterator

import requests

BASE_URL = "https://clinicaltrials.gov/api/v2/studies"
PAGE_SIZE = 1000
# Only the fields the monitor uses; keeps each page small. If the API rejects
# the list, the client retries without it (see _get).
FIELDS = ",".join([
    "NCTId", "BriefTitle", "OverallStatus", "StudyType", "Phase", "EnrollmentCount", "EnrollmentType",
    "LeadSponsorName", "LeadSponsorClass", "StartDate", "PrimaryCompletionDate", "PrimaryCompletionDateType",
    "CompletionDate", "CompletionDateType", "StudyFirstPostDate", "LastUpdatePostDate", "ResultsFirstPostDate",
    "Condition", "InterventionType", "LocationCountry", "HasResults",
])

log = logging.getLogger(__name__)


class CTGovClient:
    def __init__(self, session: requests.Session | None = None, max_retries: int = 5,
                 pause_s: float = 1.3, use_fields: bool = True):
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self.pause_s = pause_s  # ~46 requests/minute, under the published limit
        self.use_fields = use_fields

    def _get(self, params: dict) -> dict:
        if self.use_fields:
            params = {**params, "fields": FIELDS}
        for attempt in range(1, self.max_retries + 1):
            resp = self.session.get(BASE_URL, params=params, timeout=60)
            if resp.status_code == 400 and self.use_fields:
                log.warning("API rejected the field list; retrying with full records")
                self.use_fields = False
                params = {k: v for k, v in params.items() if k != "fields"}
                continue
            if resp.status_code == 429:
                log.warning("Rate limited, waiting 60s")
                time.sleep(60)
                continue
            if resp.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError(f"ClinicalTrials.gov request failed after {self.max_retries} tries")

    def studies(self, phase: str = "PHASE3", updated_since: date | None = None) -> Iterator[dict]:
        """Yield studies, most recently updated first, until `updated_since` is passed."""
        params = {"filter.advanced": f"AREA[Phase]{phase}", "pageSize": PAGE_SIZE, "sort": "LastUpdatePostDate:desc",
                  "countTotal": "true", "format": "json"}
        page = 0
        while True:
            payload = self._get(params)
            page += 1
            if page == 1 and "totalCount" in payload:
                log.info("%s studies match", payload["totalCount"])
            for study in payload.get("studies", []):
                if updated_since and _last_update(study) and _last_update(study) < updated_since.isoformat():
                    return
                yield study
            token = payload.get("nextPageToken") or payload.get("pageToken")
            if not token:
                return
            params["pageToken"] = token
            time.sleep(self.pause_s)


def _last_update(study: dict) -> str | None:
    return (((study.get("protocolSection") or {}).get("statusModule") or {})
            .get("lastUpdatePostDateStruct") or {}).get("date")
