from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, ProcessorError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(ProcessorError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(ProcessorError("the document was already read")) == ("the document was already read")
