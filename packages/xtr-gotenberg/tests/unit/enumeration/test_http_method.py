from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import HttpMethod


@pytest.mark.parametrize("method", list(HttpMethod))
def test_a_method_is_sent_as_the_header_value_gotenberg_reads(method: HttpMethod) -> None:
    assert f"{method}" == method.value


def test_a_method_is_read_back_from_its_value() -> None:
    assert HttpMethod("PATCH") is HttpMethod.PATCH
