from __future__ import annotations

import pytest

from xtr_csp.bundle import ClickjackingConfig, CrossOriginIsolationConfig, CspConfig
from xtr_csp.exception import InvalidConfigurationError, InvalidDirectiveError


def test_it_builds_with_no_arguments_and_sends_nothing() -> None:
    config = CspConfig()

    assert (
        dict(config.enforce),
        dict(config.report),
        dict(config.reporting_endpoints),
        config.content_type_nosniff,
        config.referrer_policy,
        dict(config.permissions_policy),
    ) == ({}, {}, {}, False, (), {})


def test_by_default_every_host_and_every_media_type_gets_the_policy() -> None:
    config = CspConfig()

    assert (config.hosts, config.content_types) == ((), ())


def test_by_default_inline_code_is_hashed_with_sha256() -> None:
    assert CspConfig().hash_algorithm == "sha256"


def test_by_default_no_path_is_protected_from_framing_or_isolated() -> None:
    config = CspConfig()

    assert (config.clickjacking, config.cross_origin_isolation) == (
        ClickjackingConfig(),
        CrossOriginIsolationConfig(),
    )


def test_two_defaults_share_no_mapping() -> None:
    assert CspConfig().enforce is not CspConfig().enforce


def test_an_unknown_directive_in_the_enforced_policy_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = CspConfig(enforce={"scritp-src": ("self",)})

    assert caught.value.directive == "scritp-src"


def test_an_unknown_directive_in_the_report_only_policy_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = CspConfig(report={"img-scr": ("self",)})

    assert caught.value.directive == "img-scr"


def test_a_directive_given_a_value_it_does_not_take_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError):
        _ = CspConfig(enforce={"default-src": "self"})


def test_a_hash_a_browser_does_not_accept_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        # A configuration written by hand, which no type checker may have read.
        _ = CspConfig(hash_algorithm="md5")  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]

    assert caught.value.setting == "hash_algorithm"


def test_every_referrer_policy_a_browser_knows_is_taken() -> None:
    policies = (
        "no-referrer",
        "no-referrer-when-downgrade",
        "origin",
        "origin-when-cross-origin",
        "same-origin",
        "strict-origin",
        "strict-origin-when-cross-origin",
        "unsafe-url",
    )

    assert CspConfig(referrer_policy=policies).referrer_policy == policies


def test_a_referrer_policy_a_browser_does_not_know_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(referrer_policy=("no-referer",))

    assert caught.value.setting == "referrer_policy"
    assert "no-referer" in caught.value.reason


def test_a_reporting_endpoint_with_no_url_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(reporting_endpoints={"csp": ""})

    assert caught.value.setting == "reporting_endpoints"
    assert "csp" in caught.value.reason


def test_a_reporting_endpoint_with_no_group_name_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(reporting_endpoints={"": "/_csp/report"})

    assert caught.value.setting == "reporting_endpoints"


@pytest.mark.parametrize(
    "source",
    ["https://a.example\r\nSet-Cookie: x=1", "self; script-src *", "https://a.example,'self'"],
    ids=["line break", "semicolon", "comma"],
)
def test_a_source_a_header_cannot_carry_is_refused(source: str) -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = CspConfig(enforce={"script-src": (source,)})

    assert caught.value.directive == "script-src"


def test_none_beside_another_source_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = CspConfig(report={"script-src": ("none", "self")})

    assert caught.value.directive == "script-src"


def test_a_policy_every_header_can_carry_builds() -> None:
    enforce: dict[str, tuple[str, ...] | bool | str] = {
        "default-src": ("self", "https://cdn.example.com:8443/assets/"),
        "img-src": ("self", "data:", "*.example.com"),
        "script-src": ("strict-dynamic", "sha256-ab+/c="),
        "object-src": ("none",),
        "sandbox": ("allow-scripts",),
        "report-uri": ("/_csp/report",),
        "report-to": "csp",
        "upgrade-insecure-requests": True,
    }

    assert dict(CspConfig(enforce=enforce).enforce) == enforce


@pytest.mark.parametrize(
    "policy",
    ["no-referrer\r\nSet-Cookie: x=1", "no-referrer, unsafe-url", "no-referrer;"],
    ids=["line break", "comma", "semicolon"],
)
def test_a_referrer_policy_a_header_cannot_carry_is_refused(policy: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(referrer_policy=(policy,))

    assert caught.value.setting == "referrer_policy"


def test_reporting_endpoints_a_header_can_carry_are_taken() -> None:
    endpoints = {
        "csp": "https://shop.example.com/_csp/report?from=policy&v=1,2",
        "csp-v2.coop_*": "/_csp/report",
    }

    assert dict(CspConfig(reporting_endpoints=endpoints).reporting_endpoints) == endpoints


@pytest.mark.parametrize(
    "group",
    ["CSP", "1csp", "-csp", "csp group", "csp\r\nSet-Cookie", "csp;x", "csp,x", '"csp"', "csp\x00"],
    ids=[
        "upper case",
        "digit first",
        "dash first",
        "space",
        "line break",
        "semicolon",
        "comma",
        "quoted",
        "control",
    ],
)
def test_a_reporting_group_name_a_header_cannot_carry_is_refused(group: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(reporting_endpoints={group: "/_csp/report"})

    assert caught.value.setting == "reporting_endpoints"
    assert repr(group) in caught.value.reason


@pytest.mark.parametrize(
    "url",
    [
        "https://a.example/\r\nSet-Cookie: x=1",
        'https://a.example/"x',
        "https://a.example/\\x",
        "https://a.example/a b",
        "https://a.example/\x00",
        "https://a.example/\x7f",
        "https://bücher.example/",
    ],
    ids=["line break", "double quote", "backslash", "space", "nul", "delete", "non-ascii"],
)
def test_a_reporting_url_a_header_cannot_carry_is_refused(url: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(reporting_endpoints={"csp": url})

    assert caught.value.setting == "reporting_endpoints"
    assert repr(url) in caught.value.reason


def test_a_permissions_policy_a_header_can_carry_is_taken() -> None:
    policies = {
        "camera": (),
        "geolocation": ("self", "https://maps.example.com:8443"),
        "fullscreen": ("*",),
        "publickey-credentials-get": ("self", "src"),
    }

    assert dict(CspConfig(permissions_policy=policies).permissions_policy) == policies


@pytest.mark.parametrize(
    "feature",
    ["Camera", "camera=()", "camera, microphone", "camera;", "cam\r\nera", "", "2d"],
    ids=["upper case", "equals", "comma", "semicolon", "line break", "empty", "digit first"],
)
def test_a_permissions_feature_a_header_cannot_carry_is_refused(feature: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(permissions_policy={feature: ("self",)})

    assert caught.value.setting == "permissions_policy"
    assert repr(feature) in caught.value.reason


@pytest.mark.parametrize(
    "origin",
    ['https://a.example"', "https://a.example\r\n", "https://a b", "\\", "", "https://ä.example"],
    ids=["double quote", "line break", "space", "backslash", "empty", "non-ascii"],
)
def test_a_permissions_origin_a_header_cannot_carry_is_refused(origin: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CspConfig(permissions_policy={"geolocation": ("self", origin)})

    assert caught.value.setting == "permissions_policy"
    assert repr(origin) in caught.value.reason
