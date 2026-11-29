from types import SimpleNamespace

import pytest
from gspread.exceptions import APIError

from bookswap import sheet_cache


class FakeSheet:
    def __init__(self):
        self.reads = 0
        self.rows = [["Name"], ["A"]]
        self.spreadsheet_id, self.id = "s", 1

    def get_all_values(self):
        self.reads += 1
        return list(self.rows)

    def append_row(self, row):
        self.rows.append(row)


def wrapped():
    cls = type("WS", (FakeSheet,), {})
    cls.get_all_values = sheet_cache._wrap_read("get_all_values", FakeSheet.get_all_values)
    cls.append_row = sheet_cache._wrap_write(FakeSheet.append_row)
    return cls()


def test_repeat_reads_use_one_google_call():
    sheet_cache.clear()
    ws = wrapped()
    ws.get_all_values(); ws.get_all_values(); ws.get_all_values()
    assert ws.reads == 1


def test_a_write_shows_on_the_next_read():
    sheet_cache.clear()
    ws = wrapped()
    assert len(ws.get_all_values()) == 2
    ws.append_row(["B"])
    assert len(ws.get_all_values()) == 3
    assert ws.reads == 2


def test_rate_limit_is_retried(monkeypatch):
    monkeypatch.setattr(sheet_cache.time, "sleep", lambda s: None)
    calls = {"n": 0}
    response = SimpleNamespace(status_code=429, json=lambda: {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}}, text="quota")

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise APIError(response)
        return "ok"

    assert sheet_cache._with_retry(flaky) == "ok"
    assert calls["n"] == 3


def test_other_errors_are_not_retried(monkeypatch):
    monkeypatch.setattr(sheet_cache.time, "sleep", lambda s: None)
    response = SimpleNamespace(status_code=403, json=lambda: {"error": {"code": 403, "message": "no", "status": "PERMISSION_DENIED"}}, text="no")
    with pytest.raises(APIError):
        sheet_cache._with_retry(lambda: (_ for _ in ()).throw(APIError(response)))
