import httpx
import pytest

import water_controller_agent.tools.consumption as consumption_module
from water_controller_agent.tools import get_consumption


class FakeResponse:
    def __init__(self, status_code=200, text='{"totalLiters": 1.5, "buckets": []}'):
        self.status_code = status_code
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=None, response=None)


class FakeClient:
    requests = []
    response = FakeResponse()

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get(self, url, params=None):
        FakeClient.requests.append((url, dict(params or {})))
        return FakeClient.response


@pytest.fixture(autouse=True)
def fake_http(monkeypatch):
    FakeClient.requests = []
    FakeClient.response = FakeResponse()
    monkeypatch.setattr(consumption_module, "get_consumption_endpoint", lambda: "http://test/api/consumption")
    monkeypatch.setattr(consumption_module.httpx, "Client", FakeClient)
    return FakeClient


def test_relative_range_builds_expected_params(fake_http):
    out = get_consumption.invoke(
        {"range": "7d", "interval": "1d", "offsetMinutes": -300, "deviceId": " dev-1 "}
    )

    assert out == '{"totalLiters": 1.5, "buckets": []}'
    assert fake_http.requests == [
        (
            "http://test/api/consumption",
            {
                "interval": "1d",
                "range": "7d",
                "offsetMinutes": -300,
                "deviceId": " dev-1 ",
            },
        )
    ]


def test_relative_range_omits_none_params(fake_http):
    get_consumption.invoke({"range": "24h", "interval": "1h"})

    assert fake_http.requests[0][1] == {"interval": "1h", "range": "24h"}


def test_date_range_builds_from_and_to(fake_http):
    get_consumption.invoke(
        {
            "interval": "1d",
            "fromDate": "2026-11-01",
            "toDate": "2026-11-08",
            "deviceId": "dev-1",
        }
    )

    assert fake_http.requests[0][1] == {
        "interval": "1d",
        "from": "2026-11-01",
        "to": "2026-11-08",
        "deviceId": "dev-1",
    }


def test_from_date_without_to_is_allowed(fake_http):
    get_consumption.invoke({"interval": "1d", "fromDate": "2026-11-01"})

    assert fake_http.requests[0][1] == {"interval": "1d", "from": "2026-11-01"}


def test_date_range_ignores_offset_minutes(fake_http):
    get_consumption.invoke(
        {"interval": "1d", "fromDate": "2026-11-01", "toDate": "2026-11-08", "offsetMinutes": -300}
    )

    assert "offsetMinutes" not in fake_http.requests[0][1]


def test_both_range_and_dates_returns_validation_error_without_request(fake_http):
    out = get_consumption.invoke(
        {"range": "7d", "interval": "1d", "fromDate": "2026-11-01"}
    )

    assert out.startswith("Validation Error: use either")
    assert fake_http.requests == []


def test_to_without_from_returns_validation_error(fake_http):
    out = get_consumption.invoke({"interval": "1d", "toDate": "2026-11-08"})

    assert out.startswith("Validation Error: 'fromDate' is required")
    assert fake_http.requests == []


def test_neither_range_nor_dates_returns_validation_error(fake_http):
    out = get_consumption.invoke({"interval": "1d"})

    assert out.startswith("Validation Error: provide either")
    assert fake_http.requests == []


def test_api_400_is_returned_as_validation_error(fake_http):
    fake_http.response = FakeResponse(status_code=400, text="range is required")

    out = get_consumption.invoke({"interval": "1d", "fromDate": "2026-11-01"})

    assert out == "Validation Error from API: range is required"


def test_http_error_is_reported(fake_http):
    class BoomClient(FakeClient):
        def get(self, url, params=None):
            raise httpx.ConnectError("connection refused")

    consumption_module.httpx.Client = BoomClient

    out = get_consumption.invoke({"interval": "1d", "range": "24h"})

    assert out.startswith("HTTP request failed:")
