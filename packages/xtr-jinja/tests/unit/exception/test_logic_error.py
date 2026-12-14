from __future__ import annotations

from xtr_jinja.exception import JinjaError, LogicError


def test_it_derives_from_the_package_base() -> None:
    assert issubclass(LogicError, JinjaError)


def test_it_is_also_a_runtime_error() -> None:
    assert isinstance(LogicError("the filter 'shout' is registered twice"), RuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(LogicError("the filter 'shout' is registered twice")) == (
        "the filter 'shout' is registered twice"
    )
