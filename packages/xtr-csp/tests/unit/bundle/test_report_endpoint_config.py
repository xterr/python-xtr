from __future__ import annotations

import re

import pytest

from xtr_csp.bundle import CspConfig, ReportEndpointConfig
from xtr_csp.exception import InvalidConfigurationError
from xtr_csp.violation.filter import InjectedScriptsNoiseDetector, SchemesNoiseDetector


def test_it_builds_with_no_arguments() -> None:
    assert ReportEndpointConfig() == ReportEndpointConfig()


def test_by_default_reports_are_logged_as_notices() -> None:
    assert ReportEndpointConfig().log_level == "notice"


def test_by_default_both_noise_detectors_are_selected() -> None:
    assert ReportEndpointConfig().filters == ("schemes", "injected_scripts")


def test_by_default_nothing_is_dismissed() -> None:
    assert ReportEndpointConfig().dismiss == {}


def test_the_csp_configuration_holds_one() -> None:
    assert CspConfig().report_endpoint == ReportEndpointConfig()


@pytest.mark.parametrize("log_level", ["debug", "WARNING", "Error"])
def test_a_level_is_named_in_any_case(log_level: str) -> None:
    assert ReportEndpointConfig(log_level=log_level).log_level == log_level


def test_a_level_that_does_not_exist_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="log_level"):
        _ = ReportEndpointConfig(log_level="loud")


def test_the_selected_filters_name_their_noise_detectors_in_order() -> None:
    config = ReportEndpointConfig(filters=("injected_scripts", "schemes"))

    assert config.noise_detectors() == (InjectedScriptsNoiseDetector, SchemesNoiseDetector)


def test_no_filter_may_be_selected() -> None:
    assert ReportEndpointConfig(filters=()).noise_detectors() == ()


def test_a_filter_that_does_not_exist_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="filters"):
        _ = ReportEndpointConfig(filters=("schemes", "domains"))


def test_a_dismiss_rule_is_checked_when_built() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape("/[/")):
        _ = ReportEndpointConfig(dismiss={"/[/": ("*",)})
