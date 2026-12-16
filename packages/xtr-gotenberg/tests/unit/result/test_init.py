from __future__ import annotations

from xtr_gotenberg import result


def test_every_exported_name_resolves() -> None:
    assert [name for name in result.__all__ if not hasattr(result, name)] == []


def test_it_exports_every_result() -> None:
    assert sorted(result.__all__) == [
        "AbstractResult",
        "GotenbergAsyncResult",
        "GotenbergFileResult",
        "GotenbergJsonResult",
    ]
