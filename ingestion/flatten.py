"""Flatten one ClinicalTrials.gov v2 study into a row of strings.

Dates stay as the registry gives them ("2024-03" or "2024-03-15"): turning
partial dates into real dates is a documented choice made in dbt, not here.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

# Columns in the raw table. The schema-drift check compares incoming keys to this contract.
CONTRACT = [
    "nct_id", "brief_title", "overall_status", "study_type", "phases", "enrollment_count",
    "enrollment_type", "lead_sponsor_name", "lead_sponsor_class", "start_date",
    "primary_completion_date", "primary_completion_date_type", "completion_date",
    "completion_date_type", "study_first_post_date", "last_update_post_date",
    "results_first_post_date", "conditions", "intervention_types", "location_countries",
    "has_results",
]


def _g(d: dict | None, *path):
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def _join(values) -> str | None:
    vals = sorted({str(v).strip() for v in (values or []) if v})
    return "|".join(vals) or None


def flatten(study: dict, loaded_at: str | None = None, load_id: str | None = None) -> dict:
    ps = study.get("protocolSection") or {}
    st = ps.get("statusModule") or {}
    de = ps.get("designModule") or {}
    sp = _g(ps, "sponsorCollaboratorsModule", "leadSponsor") or {}
    enroll = de.get("enrollmentInfo") or {}
    row = {
        "nct_id": _g(ps, "identificationModule", "nctId"),
        "brief_title": _g(ps, "identificationModule", "briefTitle"),
        "overall_status": st.get("overallStatus"),
        "study_type": de.get("studyType"),
        "phases": _join(de.get("phases")),
        "enrollment_count": None if enroll.get("count") is None else str(enroll.get("count")),
        "enrollment_type": enroll.get("type"),
        "lead_sponsor_name": sp.get("name"),
        "lead_sponsor_class": sp.get("class"),
        "start_date": _g(st, "startDateStruct", "date"),
        "primary_completion_date": _g(st, "primaryCompletionDateStruct", "date"),
        "primary_completion_date_type": _g(st, "primaryCompletionDateStruct", "type"),
        "completion_date": _g(st, "completionDateStruct", "date"),
        "completion_date_type": _g(st, "completionDateStruct", "type"),
        "study_first_post_date": _g(st, "studyFirstPostDateStruct", "date"),
        "last_update_post_date": _g(st, "lastUpdatePostDateStruct", "date"),
        "results_first_post_date": _g(st, "resultsFirstPostDateStruct", "date"),
        "conditions": _join(_g(ps, "conditionsModule", "conditions")),
        "intervention_types": _join(i.get("type") for i in (_g(ps, "armsInterventionsModule", "interventions") or [])),
        "location_countries": _join(l.get("country") for l in (_g(ps, "contactsLocationsModule", "locations") or [])),
        "has_results": None if study.get("hasResults") is None else str(bool(study.get("hasResults"))).lower(),
    }
    row["_load_id"] = load_id
    row["_loaded_at"] = loaded_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return row


def to_ndjson(studies, loaded_at=None, load_id=None) -> str:
    return "".join(json.dumps(flatten(s, loaded_at, load_id)) + "\n" for s in studies)
