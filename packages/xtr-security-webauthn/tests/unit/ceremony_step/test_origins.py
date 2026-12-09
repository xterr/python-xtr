"""An origin read as the scheme, the host and the port it names."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.ceremony_step._origins import origin_parts


@pytest.mark.parametrize(
    ("origin", "parts"),
    [
        ("https://example.com", ("https", "example.com", 443)),
        ("https://Example.COM", ("https", "example.com", 443)),
        ("https://example.com:443", ("https", "example.com", 443)),
        ("https://example.com/", ("https", "example.com", 443)),
        ("https://login.example.com:8443", ("https", "login.example.com", 8443)),
        ("http://localhost:8000", ("http", "localhost", 8000)),
        ("http://localhost", ("http", "localhost", 80)),
    ],
)
def test_an_origin_is_read_into_its_parts(origin: str, parts: tuple[str, str, int]) -> None:
    assert origin_parts(origin) == parts


@pytest.mark.parametrize(
    "origin",
    [
        "",
        "example.com",
        "ftp://example.com",
        "https://example.com/path",
        "https://example.com?query",
        "https://user@example.com",
        "https://example.com:notaport",
        "android:apk-key-hash:abc",
    ],
)
def test_anything_but_a_web_origin_is_none(origin: str) -> None:
    assert origin_parts(origin) is None
