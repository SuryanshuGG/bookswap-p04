"""Keep the live app inside Google Sheets' read limit.

Every click reruns the whole Streamlit script, and each page reads several
tabs. With a few people using the app at once that passed Google's limit of
60 reads a minute and the app stopped with an APIError.

This module wraps gspread's Worksheet so that:
- a tab is read from Google at most once every few seconds and shared by
  everyone using the app (reads come from a short in-memory copy);
- any write to a tab (append, update, delete) clears that tab's copy, so the
  next read shows the change straight away;
- a "too many requests" answer is retried after a short wait instead of
  crashing the page.
"""

import threading
import time

import gspread
from gspread.exceptions import APIError

TTL_SECONDS = 15
RETRIES = 4

_lock = threading.Lock()
_cache: dict = {}
_installed = False

_READS = ("get_all_values", "get_all_records", "col_values", "row_values")
_WRITES = ("append_row", "append_rows", "update_cell", "update", "delete_rows",
           "batch_update", "insert_row", "clear")


def _tab_key(ws) -> tuple:
    return (ws.spreadsheet_id, ws.id)


def _is_rate_limit(error: APIError) -> bool:
    try:
        return error.response.status_code in (429, 500, 503)
    except AttributeError:
        return False


def _with_retry(call):
    for attempt in range(RETRIES):
        try:
            return call()
        except APIError as error:
            if not _is_rate_limit(error) or attempt == RETRIES - 1:
                raise
            time.sleep(2 ** attempt * 1.5)


def clear():
    with _lock:
        _cache.clear()


def _wrap_read(name, original):
    def read(self, *args, **kwargs):
        key = (_tab_key(self), name, args, tuple(sorted(kwargs.items())))
        now = time.monotonic()
        with _lock:
            hit = _cache.get(key)
            if hit and now - hit[0] < TTL_SECONDS:
                return hit[1]
        value = _with_retry(lambda: original(self, *args, **kwargs))
        with _lock:
            _cache[key] = (now, value)
        return value
    return read


def _wrap_write(original):
    def write(self, *args, **kwargs):
        tab = _tab_key(self)
        try:
            return _with_retry(lambda: original(self, *args, **kwargs))
        finally:
            with _lock:
                for key in [k for k in _cache if k[0] == tab]:
                    del _cache[key]
    return write


def install():
    """Patch gspread once per process. Safe to call on every rerun."""
    global _installed
    if _installed:
        return
    worksheet = gspread.Worksheet
    for name in _READS:
        if hasattr(worksheet, name):
            setattr(worksheet, name, _wrap_read(name, getattr(worksheet, name)))
    for name in _WRITES:
        if hasattr(worksheet, name):
            setattr(worksheet, name, _wrap_write(getattr(worksheet, name)))
    _installed = True
