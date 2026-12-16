from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, PartRenderingError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(PartRenderingError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(PartRenderingError("the footer could not be rendered")) == (
        "the footer could not be rendered"
    )
