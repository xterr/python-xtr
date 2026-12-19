from __future__ import annotations

import pytest

from xtr_csp.bundle import CrossOriginPathConfig
from xtr_csp.exception import InvalidConfigurationError


def test_it_builds_with_no_arguments_and_sends_nothing() -> None:
    assert CrossOriginPathConfig().headers() == {}


def test_each_policy_is_its_own_header() -> None:
    config = CrossOriginPathConfig(coep="require-corp", coop="same-origin", corp="same-site")

    assert config.headers() == {
        "Cross-Origin-Embedder-Policy": "require-corp",
        "Cross-Origin-Opener-Policy": "same-origin",
        "Cross-Origin-Resource-Policy": "same-site",
    }


def test_report_only_moves_the_embedder_and_opener_policies_to_their_report_only_headers() -> None:
    config = CrossOriginPathConfig(coep="credentialless", coop="same-origin", report_only=True)

    assert config.headers() == {
        "Cross-Origin-Embedder-Policy-Report-Only": "credentialless",
        "Cross-Origin-Opener-Policy-Report-Only": "same-origin",
    }


def test_report_only_leaves_the_resource_policy_enforced() -> None:
    config = CrossOriginPathConfig(coep="require-corp", corp="cross-origin", report_only=True)

    assert config.headers()["Cross-Origin-Resource-Policy"] == "cross-origin"


def test_report_to_names_the_group_on_the_embedder_and_opener_policies() -> None:
    config = CrossOriginPathConfig(
        coep="require-corp", coop="same-origin", corp="same-site", report_to="isolation"
    )

    assert config.headers() == {
        "Cross-Origin-Embedder-Policy": 'require-corp; report-to="isolation"',
        "Cross-Origin-Opener-Policy": 'same-origin; report-to="isolation"',
        "Cross-Origin-Resource-Policy": "same-site",
    }


def test_an_embedder_policy_its_header_does_not_take_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginPathConfig(coep="require-crop")

    assert caught.value.setting == "coep"


def test_an_opener_policy_its_header_does_not_take_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginPathConfig(coop="same-site")

    assert caught.value.setting == "coop"


def test_a_resource_policy_its_header_does_not_take_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginPathConfig(corp="same-origin-allow-popups")

    assert caught.value.setting == "corp"


def test_report_to_without_a_policy_that_reports_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginPathConfig(corp="same-site", report_to="isolation")

    assert caught.value.setting == "report_to"


def test_report_only_without_a_policy_that_reports_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginPathConfig(corp="same-site", report_only=True)

    assert caught.value.setting == "report_only"
