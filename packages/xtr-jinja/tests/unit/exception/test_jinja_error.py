from __future__ import annotations

from xtr_jinja.exception import JinjaError


def test_it_is_an_exception() -> None:
    assert issubclass(JinjaError, Exception)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(JinjaError("the template could not be rendered")) == (
        "the template could not be rendered"
    )
