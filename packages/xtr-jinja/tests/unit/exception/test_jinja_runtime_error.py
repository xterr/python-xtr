from __future__ import annotations

from xtr_jinja.exception import JinjaError, JinjaRuntimeError


def test_it_derives_from_the_package_base() -> None:
    assert issubclass(JinjaRuntimeError, JinjaError)


def test_it_is_also_a_runtime_error() -> None:
    assert isinstance(JinjaRuntimeError("no unit of work is under way"), RuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(JinjaRuntimeError("no unit of work is under way")) == "no unit of work is under way"
