from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from starlette.datastructures import MutableHeaders
from xtr_http_message import ServerRequest

from xtr_csp import DirectiveSet, Policy, PolicyHeaders

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

NO_SIGNATURES: Mapping[str, Sequence[str]] = {}
NONCE: Mapping[str, Sequence[str]] = {"script-src": ["'nonce-abc'"]}
CSP = "content-security-policy"
CSP_REPORT_ONLY = "content-security-policy-report-only"


def _policy(directives: Mapping[str, Sequence[str] | bool | str]) -> DirectiveSet:
    return Policy.from_mapping(directives).directives


def _request(uri: str = "https://shop.example.com/books") -> ServerRequest:
    return ServerRequest("GET", uri)


def _headers(raw: Mapping[str, str] | None = None) -> MutableHeaders:
    headers = MutableHeaders()
    for name, value in (raw or {}).items():
        headers[name] = value
    return headers


def _enforcing(*, hosts: Sequence[str] = (), content_types: Sequence[str] = ()) -> PolicyHeaders:
    return PolicyHeaders(
        _policy({"default-src": ["self"]}),
        _policy({}),
        hosts=hosts,
        content_types=content_types,
    )


def test_it_applies_to_any_response_when_nothing_narrows_it() -> None:
    assert _enforcing().applies(_request(), _headers({"content-type": "image/png"}), 200)


@pytest.mark.parametrize("status", [300, 301, 302, 303, 304, 307, 308, 399])
def test_it_never_applies_to_a_redirect(status: int) -> None:
    assert not _enforcing().applies(_request(), _headers(), status)


@pytest.mark.parametrize("status", [200, 204, 400, 404, 500])
def test_it_applies_to_any_other_status(status: int) -> None:
    assert _enforcing().applies(_request(), _headers(), status)


def test_it_applies_to_a_host_it_names() -> None:
    policy_headers = _enforcing(hosts=("shop.example.com",))

    assert policy_headers.applies(_request(), _headers(), 200)


def test_a_host_is_matched_without_case() -> None:
    policy_headers = _enforcing(hosts=("Shop.Example.COM",))

    assert policy_headers.applies(_request("https://SHOP.example.com/"), _headers(), 200)


def test_it_does_not_apply_to_a_host_it_does_not_name() -> None:
    policy_headers = _enforcing(hosts=("example.com",))

    assert not policy_headers.applies(_request(), _headers(), 200)


def test_a_host_is_matched_exactly_never_as_a_suffix() -> None:
    policy_headers = _enforcing(hosts=("example.com",))

    assert not policy_headers.applies(_request("https://evil-example.com/"), _headers(), 200)


def test_it_applies_to_a_media_type_it_names_whatever_its_parameters() -> None:
    policy_headers = _enforcing(content_types=("text/html",))

    assert policy_headers.applies(
        _request(), _headers({"content-type": "text/html; charset=utf-8"}), 200
    )


def test_a_media_type_is_matched_without_case() -> None:
    policy_headers = _enforcing(content_types=("Text/HTML",))

    assert policy_headers.applies(_request(), _headers({"content-type": "TEXT/html"}), 200)


def test_it_does_not_apply_to_a_media_type_it_does_not_name() -> None:
    policy_headers = _enforcing(content_types=("text/html",))

    assert not policy_headers.applies(
        _request(), _headers({"content-type": "application/json"}), 200
    )


def test_it_does_not_apply_to_a_response_with_no_media_type_when_it_names_some() -> None:
    policy_headers = _enforcing(content_types=("text/html",))

    assert not policy_headers.applies(_request(), _headers(), 200)


def test_it_writes_the_enforced_policy_with_the_signatures() -> None:
    headers = _headers()

    _enforcing().write(headers, NONCE)

    assert headers[CSP] == "default-src 'self'; script-src 'self' 'nonce-abc'"


def test_it_writes_the_report_only_policy_with_the_signatures() -> None:
    headers = _headers()
    policy_headers = PolicyHeaders(_policy({}), _policy({"script-src": ["self"]}))

    policy_headers.write(headers, NONCE)

    assert headers[CSP_REPORT_ONLY] == "script-src 'self' 'nonce-abc'"


def test_an_empty_policy_writes_no_header() -> None:
    headers = _headers()

    _enforcing().write(headers, NONCE)

    assert CSP_REPORT_ONLY not in headers


def test_it_writes_both_policies_when_both_are_set() -> None:
    headers = _headers()
    policy_headers = PolicyHeaders(
        _policy({"default-src": ["self"]}), _policy({"default-src": ["none"]})
    )

    policy_headers.write(headers, NO_SIGNATURES)

    assert (headers[CSP], headers[CSP_REPORT_ONLY]) == ("default-src 'self'", "default-src 'none'")


def test_a_policy_the_response_already_carries_is_kept() -> None:
    headers = _headers({"Content-Security-Policy": "default-src 'none'"})

    _enforcing().write(headers, NONCE)

    assert headers.getlist(CSP) == ["default-src 'none'"]


def test_a_report_only_policy_the_response_already_carries_is_kept() -> None:
    headers = _headers({"Content-Security-Policy-Report-Only": "img-src 'none'"})
    policy_headers = PolicyHeaders(_policy({}), _policy({"img-src": ["self"]}))

    policy_headers.write(headers, NO_SIGNATURES)

    assert headers.getlist(CSP_REPORT_ONLY) == ["img-src 'none'"]


def test_it_writes_the_reporting_endpoints() -> None:
    headers = _headers()
    policy_headers = PolicyHeaders(
        _policy({"default-src": ["self"], "report-to": "csp"}),
        _policy({}),
        reporting_endpoints={"csp": "https://example.com/_csp/report", "other": "/reports"},
    )

    policy_headers.write(headers, NO_SIGNATURES)

    assert headers["reporting-endpoints"] == (
        'csp="https://example.com/_csp/report", other="/reports"'
    )


def test_it_writes_no_reporting_endpoints_when_none_are_configured() -> None:
    headers = _headers()

    _enforcing().write(headers, NO_SIGNATURES)

    assert "reporting-endpoints" not in headers


def test_reporting_endpoints_the_response_already_carries_are_kept() -> None:
    headers = _headers({"Reporting-Endpoints": 'own="/own"'})
    policy_headers = PolicyHeaders(
        _policy({"default-src": ["self"]}), _policy({}), reporting_endpoints={"csp": "/csp"}
    )

    policy_headers.write(headers, NO_SIGNATURES)

    assert headers.getlist("reporting-endpoints") == ['own="/own"']


@pytest.mark.parametrize("name", ["default-src", "script-src", "style-src"])
def test_an_enforced_policy_restricting_inline_code_needs_a_nonce(name: str) -> None:
    assert PolicyHeaders(_policy({name: ["self"]}), _policy({})).needs_nonce()


@pytest.mark.parametrize("name", ["default-src", "script-src", "style-src"])
def test_a_report_only_policy_restricting_inline_code_needs_a_nonce(name: str) -> None:
    assert PolicyHeaders(_policy({}), _policy({name: ["self"]})).needs_nonce()


@pytest.mark.parametrize(
    "directives",
    [
        {"default-src": ["none"]},
        {"script-src": ["none"], "style-src": ["none"]},
        {"default-src": ["self"], "script-src": ["none"], "style-src": ["none"]},
        {"script-src": ["self", "unsafe-inline"], "style-src-elem": ["none"]},
    ],
)
def test_a_policy_closed_or_open_to_all_inline_code_needs_no_nonce(
    directives: Mapping[str, Sequence[str]],
) -> None:
    assert not PolicyHeaders(_policy(directives), _policy(directives)).needs_nonce()


def test_a_closed_enforced_policy_beside_a_signable_report_only_one_needs_a_nonce() -> None:
    policy_headers = PolicyHeaders(
        _policy({"default-src": ["none"]}), _policy({"script-src": ["self"]})
    )

    assert policy_headers.needs_nonce()


def test_a_policy_signing_only_its_elem_directive_needs_a_nonce() -> None:
    policy_headers = PolicyHeaders(
        _policy({"default-src": ["none"], "script-src-elem": ["self"]}), _policy({})
    )

    assert policy_headers.needs_nonce()


def test_a_policy_leaving_inline_code_alone_needs_no_nonce() -> None:
    policy_headers = PolicyHeaders(
        _policy({"img-src": ["self"]}), _policy({"frame-ancestors": ["none"]})
    )

    assert not policy_headers.needs_nonce()
