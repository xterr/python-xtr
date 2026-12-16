from __future__ import annotations

from xtr_gotenberg.exception import GotenbergError, GotenbergRuntimeError


def test_it_derives_from_the_package_base() -> None:
    assert issubclass(GotenbergRuntimeError, GotenbergError)


def test_it_is_also_a_runtime_error() -> None:
    assert isinstance(GotenbergRuntimeError("no Gotenberg URL is configured"), RuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(GotenbergRuntimeError("no Gotenberg URL is configured")) == (
        "no Gotenberg URL is configured"
    )
