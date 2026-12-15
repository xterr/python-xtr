from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_http_client.internal.masked_header_names import masked_header_names

if TYPE_CHECKING:
    from xtr_http_client_contracts import RequestOptions


@pytest.mark.parametrize(
    "options",
    [{}, {"extra": {}}, {"extra": {"trace_content": False}}],
    ids=["no extra", "empty extra", "another extra"],
)
def test_a_request_naming_no_header_masks_none(options: RequestOptions) -> None:
    assert masked_header_names(options) == frozenset()


@pytest.mark.parametrize(
    "named",
    [("X-Hook", "X-Key"), ["X-Hook", "X-Key"], frozenset({"X-Hook", "X-Key"})],
    ids=["tuple", "list", "set"],
)
def test_the_headers_a_request_names_are_masked_whatever_their_case(named: object) -> None:
    assert masked_header_names({"extra": {"trace_masked_headers": named}}) == {"x-hook", "x-key"}


def test_one_header_may_be_named_alone() -> None:
    assert masked_header_names({"extra": {"trace_masked_headers": "X-Hook"}}) == {"x-hook"}


@pytest.mark.parametrize("named", [True, 7, None, {"X-Hook": True}], ids=str)
def test_a_hint_naming_no_header_masks_none(named: object) -> None:
    assert masked_header_names({"extra": {"trace_masked_headers": named}}) == frozenset()


def test_an_entry_that_is_no_name_is_left_out() -> None:
    assert masked_header_names({"extra": {"trace_masked_headers": ("X-Hook", 7)}}) == {"x-hook"}
