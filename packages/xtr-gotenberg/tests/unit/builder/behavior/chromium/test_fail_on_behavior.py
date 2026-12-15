from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.enumeration import ConsoleMessageType

if TYPE_CHECKING:
    from collections.abc import Callable

_SENT: Final[dict[str, tuple[Callable[[ChromiumBuilder], ChromiumBuilder], str]]] = {
    "failOnHttpStatusCodes": (
        lambda builder: builder.fail_on_http_status_codes(404, 599),
        "[404,599]",
    ),
    "failOnResourceHttpStatusCodes": (
        lambda builder: builder.fail_on_resource_http_status_codes(499),
        "[499]",
    ),
    "ignoreResourceHttpStatusDomains": (
        lambda builder: builder.ignore_resource_http_status_domains("sentry-cdn.com", "a.io"),
        '["sentry-cdn.com","a.io"]',
    ),
    "failOnResourceLoadingFailed": (
        lambda builder: builder.fail_on_resource_loading_failed(),
        "true",
    ),
    "ignoreResourceLoadingFailedDomains": (
        lambda builder: builder.ignore_resource_loading_failed_domains("sentry.io"),
        '["sentry.io"]',
    ),
    "failOnConsoleExceptions": (lambda builder: builder.fail_on_console_exceptions(), "true"),
    "failOnConsoleMessageTypes": (
        lambda builder: builder.fail_on_console_message_types(
            ConsoleMessageType.ERROR, ConsoleMessageType.WARNING
        ),
        '["error","warning"]',
    ),
}
"""Each field the behaviour writes: a call setting it, and what that call sends."""

_CLEARED: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "failOnResourceHttpStatusCodes": lambda builder: builder.fail_on_resource_http_status_codes(),
    "ignoreResourceHttpStatusDomains": (
        lambda builder: builder.ignore_resource_http_status_domains()
    ),
    "ignoreResourceLoadingFailedDomains": (
        lambda builder: builder.ignore_resource_loading_failed_domains()
    ),
    "failOnConsoleMessageTypes": lambda builder: builder.fail_on_console_message_types(),
}
"""Each list the behaviour sends, given no value: the field is no longer sent."""

_TURNED_OFF: Final[dict[str, Callable[[ChromiumBuilder], ChromiumBuilder]]] = {
    "failOnResourceLoadingFailed": lambda builder: builder.fail_on_resource_loading_failed(
        fail=False
    ),
    "failOnConsoleExceptions": lambda builder: builder.fail_on_console_exceptions(fail=False),
}
"""Each flag the behaviour sends, turned off."""


@pytest.mark.parametrize("field", list(_SENT))
def test_each_field_is_sent_as_gotenberg_reads_it(field: str) -> None:
    setter, sent = _SENT[field]

    assert setter(chromium_builder()).build_payload().body == {field: sent}


@pytest.mark.parametrize("field", list(_CLEARED))
def test_a_list_given_no_value_is_no_longer_sent(field: str) -> None:
    setter, _ = _SENT[field]

    builder = _CLEARED[field](setter(chromium_builder()))

    assert builder.build_payload().body == {}


def test_no_status_code_given_has_the_page_fail_on_none() -> None:
    builder = chromium_builder().fail_on_http_status_codes()

    assert builder.build_payload().body == {"failOnHttpStatusCodes": "[]"}


def test_status_codes_given_again_take_the_place_of_those_given_before() -> None:
    builder = chromium_builder().fail_on_http_status_codes(404).fail_on_http_status_codes(500)

    assert builder.build_payload().body == {"failOnHttpStatusCodes": "[500]"}


@pytest.mark.parametrize("field", list(_TURNED_OFF))
def test_a_failure_turned_off_is_sent_as_false(field: str) -> None:
    assert _TURNED_OFF[field](chromium_builder()).build_payload().body == {field: "false"}


def test_every_setter_is_an_option_an_application_may_configure() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert {
        name: (nodes[name].value_type, nodes[name].variadic)
        for name in (
            "fail_on_http_status_codes",
            "fail_on_resource_http_status_codes",
            "ignore_resource_http_status_domains",
            "fail_on_resource_loading_failed",
            "ignore_resource_loading_failed_domains",
            "fail_on_console_exceptions",
            "fail_on_console_message_types",
        )
    } == {
        "fail_on_http_status_codes": (int, True),
        "fail_on_resource_http_status_codes": (int, True),
        "ignore_resource_http_status_domains": (str, True),
        "fail_on_resource_loading_failed": (bool, False),
        "ignore_resource_loading_failed_domains": (str, True),
        "fail_on_console_exceptions": (bool, False),
        "fail_on_console_message_types": (ConsoleMessageType, True),
    }


@pytest.mark.parametrize("field", list(_SENT))
def test_each_setter_hands_back_the_builder(field: str) -> None:
    builder = chromium_builder()
    setter, _ = _SENT[field]

    assert setter(builder) is builder
