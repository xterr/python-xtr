from __future__ import annotations

from xtr_gotenberg import testing


def test_every_exported_name_resolves() -> None:
    assert [name for name in testing.__all__ if not hasattr(testing, name)] == []


def test_it_exports_the_asserter_the_file_result_and_what_is_recorded() -> None:
    assert sorted(testing.__all__) == [
        "GotenbergClientAsserter",
        "RecordedCall",
        "RecordedPart",
        "mock_file_result",
    ]
