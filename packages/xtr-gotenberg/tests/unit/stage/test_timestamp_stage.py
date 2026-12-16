from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import TimestampStage


def test_the_authority_is_sent() -> None:
    assert TimestampStage("https://tsa.example.com").to_json() == {
        "op": "timestamp",
        "timestampUrl": "https://tsa.example.com",
    }


@pytest.mark.parametrize("url", ["", "tsa.example.com", "ftp://tsa.example.com"])
def test_an_authority_that_is_not_an_http_url_is_refused(url: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="timestamp_url"):
        _ = TimestampStage(url)


def test_it_reads_no_file() -> None:
    assert TimestampStage("https://tsa.example.com").files() == ()
