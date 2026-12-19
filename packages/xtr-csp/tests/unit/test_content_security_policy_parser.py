from __future__ import annotations

import pytest

from xtr_csp import ContentSecurityPolicyParser

KEYWORDS = [
    "self",
    "unsafe-inline",
    "unsafe-eval",
    "wasm-unsafe-eval",
    "strict-dynamic",
    "unsafe-hashes",
    "report-sample",
    "unsafe-allow-redirects",
    "none",
    "inline-speculation-rules",
]


@pytest.mark.parametrize("keyword", KEYWORDS)
def test_a_keyword_is_quoted(keyword: str) -> None:
    assert ContentSecurityPolicyParser().parse_source_list([keyword]) == (f"'{keyword}'",)


@pytest.mark.parametrize("token", ["nonce-abc", "sha256-abc=", "sha384-abc=", "sha512-abc="])
def test_a_nonce_or_a_hash_is_quoted(token: str) -> None:
    assert ContentSecurityPolicyParser().parse_source_list([token]) == (f"'{token}'",)


@pytest.mark.parametrize("token", ["'self'", "'nonce-abc'", "'sha256-abc='"])
def test_a_quoted_token_is_kept_as_it_is(token: str) -> None:
    assert ContentSecurityPolicyParser().parse_source_list([token]) == (token,)


@pytest.mark.parametrize(
    "token", ["https://cdn.example", "*.example.com", "data:", "*", "allow-scripts"]
)
def test_a_host_a_scheme_or_another_token_is_left_unquoted(token: str) -> None:
    assert ContentSecurityPolicyParser().parse_source_list([token]) == (token,)


def test_the_sources_keep_their_order() -> None:
    sources = ContentSecurityPolicyParser().parse_source_list(
        ["https://cdn.example", "self", "nonce-abc"]
    )

    assert sources == ("https://cdn.example", "'self'", "'nonce-abc'")
