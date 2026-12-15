from __future__ import annotations

import pytest

from xtr_gotenberg.builder.pdf import TimestampPdfBuilder
from xtr_gotenberg.bundle import TimestampPdfOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def test_it_configures_the_timestamp_builder() -> None:
    assert TimestampPdfOptionsConfig.builder_class is TimestampPdfBuilder


def test_a_timestamp_authority_gotenberg_can_reach_is_taken() -> None:
    url = "http://tsa.example.com"

    assert TimestampPdfOptionsConfig(timestamp_url=url).timestamp_url == url


def test_a_timestamp_authority_that_is_no_http_url_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"timestamp_url .* http:// or"):
        _ = TimestampPdfOptionsConfig(timestamp_url="ftp://tsa.example.com")
