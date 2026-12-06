import json
from pathlib import Path

from ingestion.ctgov_client import CTGovClient
from ingestion.flatten import CONTRACT, flatten

FIXTURE = json.loads((Path(__file__).parent / "fixtures/sample_studies.json").read_text())["studies"]


def test_flatten_produces_exactly_the_contract_columns():
    row = flatten(FIXTURE[0], loaded_at="t", load_id="L1")
    assert set(row) == set(CONTRACT) | {"_load_id", "_loaded_at"}
    assert row["nct_id"].startswith("NCT")
    assert row["has_results"] in ("true", "false")


def test_flatten_handles_missing_modules():
    row = flatten({"protocolSection": {"identificationModule": {"nctId": "NCT00000001"}}})
    assert row["nct_id"] == "NCT00000001"
    assert row["enrollment_count"] is None and row["location_countries"] is None


class FakeResp:
    def __init__(self, code, payload=None):
        self.status_code, self._p = code, payload

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append(dict(params))
        if len(self.calls) == 1:  # first call rejects the field list
            return FakeResp(400)
        page = 0 if "pageToken" not in params else 1
        studies = FIXTURE[page * 30:(page + 1) * 30]
        payload = {"studies": studies, "totalCount": 60}
        if page == 0:
            payload["nextPageToken"] = "abc"
        return FakeResp(200, payload)


def test_client_pages_and_falls_back_without_fields(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    session = FakeSession()
    rows = list(CTGovClient(session=session).studies())
    assert len(rows) == 60
    assert "fields" in session.calls[0] and "fields" not in session.calls[1]
    assert session.calls[-1]["pageToken"] == "abc"
