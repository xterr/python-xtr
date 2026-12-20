from __future__ import annotations

from xtr_csp.exception import CspError, InvalidInlineContentError


def test_it_is_a_csp_error_and_a_value_error() -> None:
    error = InvalidInlineContentError("script", "it holds no element")

    assert isinstance(error, CspError)
    assert isinstance(error, ValueError)


def test_it_carries_the_tag_and_the_reason() -> None:
    error = InvalidInlineContentError("style", "it holds no element")

    assert (error.tag, error.reason) == ("style", "it holds no element")


def test_its_message_names_the_tag_and_the_reason() -> None:
    error = InvalidInlineContentError("script", "it holds no element")

    assert str(error) == "invalid inline <script> content: it holds no element"
