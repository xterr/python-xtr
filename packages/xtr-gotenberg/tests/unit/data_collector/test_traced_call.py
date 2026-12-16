from __future__ import annotations

import json

from xtr_gotenberg.data_collector import TracedCall


def _answered() -> TracedCall:
    return TracedCall(
        "HtmlPdfBuilder",
        "forms/chromium/convert/html",
        {"kind": "mapping", "type": "dict", "items": [], "truncated": 0},
        ("Gotenberg-Output-Filename: invoice",),
        status=200,
        file_name="invoice.pdf",
        content_type="application/pdf",
        size=8,
        gotenberg_version="9.14.0",
        duration_ms=250.0,
    )


def test_a_call_is_kept_as_plain_data() -> None:
    assert _answered().to_data() == {
        "builder": "HtmlPdfBuilder",
        "endpoint": "forms/chromium/convert/html",
        "fields": {"kind": "mapping", "type": "dict", "items": [], "truncated": 0},
        "headers": ["Gotenberg-Output-Filename: invoice"],
        "status": 200,
        "file_name": "invoice.pdf",
        "content_type": "application/pdf",
        "size": 8,
        "gotenberg_version": "9.14.0",
        "duration_ms": 250.0,
        "error": None,
    }


def test_what_it_keeps_is_written_as_json() -> None:
    data = _answered().to_data()

    assert json.loads(json.dumps(data)) == data


def test_a_call_still_waiting_for_its_answer_has_none_yet() -> None:
    waiting = TracedCall(None, "forms/pdf/merge", {}, ())

    assert waiting.to_data() == {
        "builder": None,
        "endpoint": "forms/pdf/merge",
        "fields": {},
        "headers": [],
        "status": None,
        "file_name": None,
        "content_type": None,
        "size": None,
        "gotenberg_version": None,
        "duration_ms": None,
        "error": None,
    }
