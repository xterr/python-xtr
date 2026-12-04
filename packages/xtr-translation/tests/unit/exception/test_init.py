from __future__ import annotations

from xtr_translation_contracts import exception as contract_exception

from xtr_translation import exception


def test_the_errors_of_the_contract_are_reachable_from_here_too() -> None:
    for name in contract_exception.__all__:
        assert getattr(exception, name) is getattr(contract_exception, name)
