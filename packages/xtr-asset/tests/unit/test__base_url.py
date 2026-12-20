from __future__ import annotations

import pytest

from xtr_asset._base_url import names_a_host


@pytest.mark.parametrize(
    "base_url",
    [
        "https://cdn.example.com",
        "HTTPS://CDN.EXAMPLE.COM/build",
        "http://cdn.example.com:8080/",
        "//cdn.example.com",
    ],
)
def test_a_scheme_and_a_host_or_a_host_behind_a_double_slash_names_a_host(base_url: str) -> None:
    assert names_a_host(base_url)


@pytest.mark.parametrize(
    "base_url",
    [
        "cdn.example.com",
        "localhost:8080",
        "cdn.example.com:443",
        "/build",
        "https:///build",
        "///build",
        "",
    ],
)
def test_a_url_with_no_host_after_a_double_slash_names_none(base_url: str) -> None:
    assert not names_a_host(base_url)
