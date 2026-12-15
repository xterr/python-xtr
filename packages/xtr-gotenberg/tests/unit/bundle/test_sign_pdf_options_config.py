from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import SignPdfBuilder
from xtr_gotenberg.bundle import SignPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_sign_builder() -> None:
    assert SignPdfOptionsConfig.builder_class is SignPdfBuilder


def test_a_timestamp_authority_gotenberg_can_reach_is_taken() -> None:
    url = "https://tsa.example.com/rfc3161"

    assert SignPdfOptionsConfig(timestamp_url=url).timestamp_url == url


def test_a_timestamp_authority_that_is_no_http_url_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"timestamp_url .* http:// or"):
        _ = SignPdfOptionsConfig(timestamp_url="tsa.example.com")
