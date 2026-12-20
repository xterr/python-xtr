from __future__ import annotations

import pytest

from xtr_asset._absolute_url import is_absolute_url


@pytest.mark.parametrize(
    "path",
    [
        "https://cdn.example.com/app.css",
        "HTTPS://CDN.EXAMPLE.COM/app.css",
        "//cdn.example.com/app.css",
        "data:image/png;base64,AAAA",
        "mailto:someone@example.com",
        "tel:+40700000000",
        "git+ssh://example.com/repo",
    ],
)
def test_a_path_with_a_scheme_or_a_leading_double_slash_is_absolute(path: str) -> None:
    assert is_absolute_url(path)


@pytest.mark.parametrize(
    "path",
    [
        "app.css",
        "/app.css",
        "assets/main-A1.js",
        "images/a:b.png",
        "1http://example.com",
        "",
    ],
)
def test_a_path_without_one_is_not_absolute(path: str) -> None:
    assert not is_absolute_url(path)
