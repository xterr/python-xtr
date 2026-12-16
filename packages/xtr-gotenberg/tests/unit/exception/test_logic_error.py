from __future__ import annotations

from xtr_gotenberg.exception import GotenbergError, LogicError


def test_it_derives_from_the_package_base() -> None:
    assert issubclass(LogicError, GotenbergError)


def test_it_is_also_a_runtime_error() -> None:
    assert isinstance(LogicError("the builder declares no endpoint"), RuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(LogicError("the builder declares no endpoint")) == (
        "the builder declares no endpoint"
    )
