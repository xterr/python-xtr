from __future__ import annotations

from xtr_gotenberg import decorator


def test_every_exported_name_resolves() -> None:
    assert [name for name in decorator.__all__ if not hasattr(decorator, name)] == []


def test_it_exports_the_three_declarations_a_builder_writes() -> None:
    assert sorted(decorator.__all__) == [
        "configuration_node",
        "normalize_headers",
        "normalize_payload",
    ]
