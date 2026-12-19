from __future__ import annotations

from xtr_csp.exception import CspError, PolicySealedError


def test_it_is_a_csp_error_and_a_runtime_error() -> None:
    error = PolicySealedError("script-src")

    assert isinstance(error, CspError)
    assert isinstance(error, RuntimeError)


def test_it_carries_the_directive() -> None:
    assert PolicySealedError("style-src").directive == "style-src"


def test_its_message_says_inline_hashes_cannot_be_used_in_a_streamed_response() -> None:
    error = PolicySealedError("script-src")

    assert "inline hashes cannot be used in a streamed response" in str(error)
    assert "script-src" in str(error)
