from __future__ import annotations

import json
import re
from typing import final, override

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING, BehaviorBuilder, behavior_builder
from tests.support.recording_client import RecordingClient
from tests.support.streamed_response import streamed
from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, WebhookConfigurationError
from xtr_gotenberg.stage import RotateStage
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import (
    WebhookConfiguration,
    WebhookConfigurationRegistry,
    WebhookConfigurationRegistryInterface,
)

_URL = "Gotenberg-Webhook-Url"
_EVENTS_URL = "Gotenberg-Webhook-Events-Url"
_METHOD = "Gotenberg-Webhook-Method"
_EXTRA = "Gotenberg-Webhook-Extra-Http-Headers"
_FILE = "https://hooks.example.com/file"
_EVENTS = "https://hooks.example.com/events"


def _headers(builder: BehaviorBuilder) -> dict[str, str]:
    return dict(builder.build_payload().headers)


def test_webhook_url_names_where_the_file_and_its_events_go() -> None:
    assert _headers(behavior_builder().webhook_url(_FILE, _EVENTS)) == {
        _URL: _FILE,
        _EVENTS_URL: _EVENTS,
    }


def test_webhook_url_names_the_method_the_file_is_uploaded_with() -> None:
    builder = behavior_builder().webhook_url(_FILE, _EVENTS, HttpMethod.PATCH)

    assert _headers(builder)[_METHOD] == "PATCH"


def test_webhook_url_without_a_method_leaves_gotenberg_s_own() -> None:
    builder = (
        behavior_builder().webhook_url(_FILE, _EVENTS, HttpMethod.PUT).webhook_url(_FILE, _EVENTS)
    )

    assert _METHOD not in _headers(builder)


@pytest.mark.parametrize(
    ("success_url", "events_url"), [("/file", _EVENTS), (_FILE, ""), (_FILE, "ftp://x/events")]
)
def test_webhook_url_refuses_a_url_gotenberg_cannot_take(success_url: str, events_url: str) -> None:
    with pytest.raises(WebhookConfigurationError, match="URL"):
        _ = behavior_builder().webhook_url(success_url, events_url)


def test_extra_headers_are_sent_as_a_json_object_an_http_header_can_carry() -> None:
    builder = behavior_builder().webhook_extra_headers({"X-Job": "42", "X-Name": "Zoë"})

    sent = _headers(builder)[_EXTRA]

    assert sent.isascii()
    assert json.loads(sent) == {"X-Job": "42", "X-Name": "Zoë"}


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({"Authorization": "Bearer t\r\nX-Injected: 1"}, id="CR LF in a value"),
        pytest.param({"Authorization": "Bearer t\n"}, id="LF ending a value"),
        pytest.param({"Authorization": "Bearer\tt"}, id="TAB in a value"),
        pytest.param({"Authorization": "Bearer t\x00"}, id="NUL in a value"),
        pytest.param({"Authorization": "Bearer t\x7f"}, id="DEL in a value"),
        pytest.param({"X-Job\n": "42"}, id="LF in a name"),
    ],
)
def test_extra_headers_holding_a_control_character_are_refused_naming_the_header(
    headers: dict[str, str],
) -> None:
    name = next(iter(headers))

    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape(repr(name))):
        _ = behavior_builder().webhook_extra_headers(headers)


def test_a_refused_extra_header_value_is_not_shown_as_it_may_be_a_credential() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = behavior_builder().webhook_extra_headers({"Authorization": "Bearer PLANTED\n"})

    assert "PLANTED" not in str(refused.value)


def test_refused_extra_headers_leave_those_given_before() -> None:
    builder = behavior_builder().webhook_extra_headers({"X-A": "1"})

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = builder.webhook_extra_headers({"X-B": "2\n"})

    assert json.loads(_headers(builder)[_EXTRA]) == {"X-A": "1"}


def test_extra_headers_given_again_take_the_place_of_those_given_before() -> None:
    builder = (
        behavior_builder().webhook_extra_headers({"X-A": "1"}).webhook_extra_headers({"X-B": "2"})
    )

    assert json.loads(_headers(builder)[_EXTRA]) == {"X-B": "2"}


def test_no_extra_header_given_leaves_the_header_out() -> None:
    builder = behavior_builder().webhook_extra_headers({"X-A": "1"}).webhook_extra_headers({})

    assert _headers(builder) == {}


def test_extra_headers_are_kept_as_they_were_given() -> None:
    given = {"X-A": "1"}
    builder = behavior_builder().webhook_extra_headers(given)

    given["X-B"] = "2"

    assert json.loads(_headers(builder)[_EXTRA]) == {"X-A": "1"}


@final
class _CountingReads(WebhookConfigurationRegistryInterface):
    """Knows one webhook, ``plain``, and counts how often a webhook is read."""

    def __init__(self) -> None:
        self.reads: list[str] = []

    @override
    async def get(self, name: str) -> WebhookConfiguration:
        self.reads.append(name)
        return WebhookConfiguration("https://plain.example.com/f", "https://plain.example.com/e")


def _reading(
    registry: WebhookConfigurationRegistryInterface,
) -> tuple[BehaviorBuilder, RecordingClient]:
    """A builder finding its webhooks in ``registry``, and the client it sends through."""
    client = RecordingClient()
    client.response = streamed(b"", status=204)
    builder = BehaviorBuilder(
        client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)), registry
    )
    return builder.files(MultipartFile(b"%PDF", "a.pdf")).stages(RotateStage(90)), client


async def _sent_headers(builder: BehaviorBuilder, client: RecordingClient) -> dict[str, str]:
    """Send ``builder`` to its webhook; return the headers ``client`` was asked to send."""
    _ = await builder.generate_async()
    [(_, payload)] = client.calls
    return {
        name: value
        for name, value in payload.headers.items()
        if name.startswith("Gotenberg-Webhook")
    }


@pytest.mark.anyio
async def test_a_named_webhook_sends_its_urls_its_method_and_its_extra_headers() -> None:
    builder, client = _reading(WebhookConfigurationRegistry({"billing": BILLING}))

    headers = await _sent_headers(builder.webhook_configuration("billing"), client)

    assert headers == {
        _URL: "https://billing.example.com/file",
        _EVENTS_URL: "https://billing.example.com/events",
        _METHOD: "PUT",
        _EXTRA: '{"Authorization":"Bearer s3cret"}',
    }


@pytest.mark.anyio
async def test_a_named_webhook_replaces_the_whole_webhook_named_before() -> None:
    builder, client = _reading(_CountingReads())
    _ = builder.webhook_url(_FILE, _EVENTS, HttpMethod.PUT).webhook_extra_headers({"X-A": "1"})

    headers = await _sent_headers(builder.webhook_configuration("plain"), client)

    assert headers == {
        _URL: "https://plain.example.com/f",
        _EVENTS_URL: "https://plain.example.com/e",
    }


@pytest.mark.anyio
async def test_urls_given_after_a_named_webhook_replace_its_own_and_keep_its_headers() -> None:
    builder, client = _reading(WebhookConfigurationRegistry({"billing": BILLING}))
    _ = builder.webhook_configuration("billing").webhook_url(_FILE, _EVENTS)

    headers = await _sent_headers(builder, client)

    assert headers == {
        _URL: _FILE,
        _EVENTS_URL: _EVENTS,
        _EXTRA: '{"Authorization":"Bearer s3cret"}',
    }


@pytest.mark.anyio
async def test_extra_headers_given_after_a_named_webhook_replace_its_own() -> None:
    builder, client = _reading(WebhookConfigurationRegistry({"billing": BILLING}))
    _ = builder.webhook_configuration("billing").webhook_extra_headers({"X-B": "2"})

    headers = await _sent_headers(builder, client)

    assert headers[_EXTRA] == '{"X-B":"2"}'


def test_naming_a_webhook_reads_nothing() -> None:
    registry = _CountingReads()
    builder, _ = _reading(registry)

    _ = builder.webhook_configuration("plain")

    assert registry.reads == []


@pytest.mark.anyio
async def test_a_named_webhook_is_read_once_its_request_is_sent() -> None:
    registry = _CountingReads()
    builder, _ = _reading(registry)
    _ = builder.webhook_configuration("plain")

    _ = await builder.generate_async()

    assert registry.reads == ["plain"]


@pytest.mark.anyio
async def test_a_name_no_webhook_is_configured_under_is_refused_before_anything_is_sent() -> None:
    builder, client = _reading(WebhookConfigurationRegistry({"billing": BILLING}))
    _ = builder.webhook_configuration("invoices")

    with pytest.raises(WebhookConfigurationError, match="'invoices'"):
        _ = await builder.generate_async()

    assert client.calls == []


def test_the_payload_of_a_named_webhook_not_read_yet_is_refused_naming_it() -> None:
    builder = behavior_builder().webhook_configuration("billing")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'billing'.*generate_async\(\)"):
        _ = builder.build_payload()


def test_the_named_webhook_is_an_option_an_application_may_configure() -> None:
    node = BehaviorBuilder.configuration_nodes()["webhook_configuration"]

    assert (node.value_type, node.variadic) == (str, False)


def test_webhook_urls_and_extra_headers_are_no_options_an_application_may_configure() -> None:
    nodes = BehaviorBuilder.configuration_nodes()

    assert {"webhook_url", "webhook_extra_headers"}.isdisjoint(nodes)


@pytest.mark.anyio
async def test_a_builder_naming_a_webhook_is_sent_by_generate_async() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)
    builder = (
        behavior_builder(client)
        .files(MultipartFile(b"%PDF", "a.pdf"))
        .stages(RotateStage(90))
        .webhook_configuration("billing")
    )

    _ = await builder.generate_async()

    assert [payload.headers[_URL] for _, payload in client.calls] == [
        "https://billing.example.com/file"
    ]


@pytest.mark.anyio
async def test_a_builder_naming_a_webhook_is_refused_by_generate() -> None:
    client = RecordingClient()
    builder = (
        behavior_builder(client).files(MultipartFile(b"%PDF", "a.pdf")).stages(RotateStage(90))
    )

    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate_async\(\)"):
        _ = await builder.webhook_url(_FILE, _EVENTS).generate()

    assert client.calls == []


def test_every_setter_hands_back_the_builder() -> None:
    builder = behavior_builder()

    assert builder.webhook_url(_FILE, _EVENTS) is builder
    assert builder.webhook_extra_headers({"X-A": "1"}) is builder
    assert builder.webhook_configuration("billing") is builder
