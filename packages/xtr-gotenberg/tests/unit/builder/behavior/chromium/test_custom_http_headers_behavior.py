from __future__ import annotations

import json
from collections.abc import Mapping

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder


def test_extra_http_headers_are_sent_as_one_json_object() -> None:
    builder = chromium_builder().extra_http_headers(
        {"X-Token": "abc", "X-Scoped": "1;scope=https://api\\.example\\.com"}
    )

    assert json.loads(str(builder.build_payload().body["extraHttpHeaders"])) == {
        "X-Token": "abc",
        "X-Scoped": "1;scope=https://api\\.example\\.com",
    }


def test_extra_http_headers_given_again_take_the_place_of_those_given_before() -> None:
    builder = chromium_builder().extra_http_headers({"X-A": "1"}).extra_http_headers({"X-B": "2"})

    assert builder.build_payload().body["extraHttpHeaders"] == '{"X-B":"2"}'


def test_no_extra_http_header_given_sends_none() -> None:
    builder = chromium_builder().extra_http_headers({"X-A": "1"}).extra_http_headers({})

    assert builder.build_payload().body == {}


def test_extra_http_headers_are_read_as_they_were_given() -> None:
    headers = {"X-A": "1"}
    builder = chromium_builder().extra_http_headers(headers)
    headers["X-A"] = "2"

    assert builder.build_payload().body["extraHttpHeaders"] == '{"X-A":"1"}'


def test_the_user_agent_is_sent_as_it_is_given() -> None:
    builder = chromium_builder().user_agent("Mozilla/5.0 (Printer)")

    assert builder.build_payload().body == {"userAgent": "Mozilla/5.0 (Printer)"}


def test_an_empty_user_agent_leaves_chromium_s_own() -> None:
    builder = chromium_builder().user_agent("Mozilla/5.0").user_agent("")

    assert builder.build_payload().body == {}


def test_both_are_options_an_application_may_configure() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert (nodes["extra_http_headers"].value_type, nodes["user_agent"].value_type) == (
        Mapping[str, str],
        str,
    )


def test_both_hand_back_the_builder() -> None:
    builder = chromium_builder()

    assert (builder.extra_http_headers({"X-A": "1"}), builder.user_agent("bot")) == (
        builder,
        builder,
    )
