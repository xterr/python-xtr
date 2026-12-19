"""A policy reporting to the endpoint, which drops the reports of one dismissed domain."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_csp.bundle import CspConfig, ReportEndpointConfig


@configure
def csp() -> CspConfig:
    return CspConfig(
        enforce={"default-src": ("self",), "report-uri": ("/_csp/report",)},
        report_endpoint=ReportEndpointConfig(dismiss={"ads.example": ("*",)}),
    )
