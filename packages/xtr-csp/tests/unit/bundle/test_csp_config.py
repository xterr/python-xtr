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
