from __future__ import annotations

import dataclasses

from xtr_csp.bundle import CspConfig, ReportEndpointConfig


def test_it_builds_with_no_arguments() -> None:
    assert ReportEndpointConfig() == ReportEndpointConfig()


def test_it_holds_no_setting_yet() -> None:
    assert dataclasses.fields(ReportEndpointConfig) == ()


def test_the_csp_configuration_holds_one() -> None:
    assert CspConfig().report_endpoint == ReportEndpointConfig()
