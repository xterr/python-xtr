from __future__ import annotations

from xtr_gotenberg.value_object import HealthStatus

_CHROMIUM_DOWN = {
    "status": "down",
    "timestamp": "2026-12-15T10:23:29Z",
    "error": "Chromium is unhealthy",
}
_LIBREOFFICE_UP = {"status": "up", "timestamp": "2026-12-15T10:23:29Z"}


def test_a_server_reporting_up_is_up() -> None:
    health = HealthStatus.parse({"status": "up", "details": {"libreoffice": _LIBREOFFICE_UP}})

    assert health.up


def test_a_server_reporting_down_is_down() -> None:
    health = HealthStatus.parse({"status": "down", "details": {"chromium": _CHROMIUM_DOWN}})

    assert not health.up


def test_a_report_naming_no_status_is_down() -> None:
    assert not HealthStatus.parse({"details": {}}).up


def test_the_details_are_what_each_module_reported() -> None:
    details = {"chromium": _CHROMIUM_DOWN, "libreoffice": _LIBREOFFICE_UP}

    health = HealthStatus.parse({"status": "down", "details": details})

    assert health.details == details


def test_a_report_without_details_has_none() -> None:
    assert HealthStatus.parse({"status": "up"}).details == {}


def test_details_that_are_not_an_object_are_left_out() -> None:
    assert HealthStatus.parse({"status": "up", "details": ["chromium"]}).details == {}
