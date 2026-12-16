from __future__ import annotations

import pytest

from xtr_gotenberg.builder import HeadersBag
from xtr_gotenberg.builder._webhook_delivery import (
    WEBHOOK_EVENTS_URL,
    WEBHOOK_EXTRA_HTTP_HEADERS,
    WEBHOOK_METHOD,
    WEBHOOK_URL,
    NamedWebhook,
    check_delivery,
    read_named_webhook,
    refuse_unread_webhook,
)
from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry


def _headers(*names: str) -> HeadersBag:
    headers = HeadersBag()
    for name in names:
        headers.set(name, "https://hooks.example.com")
    return headers


def test_a_request_naming_no_webhook_may_ask_for_the_file() -> None:
    check_delivery(_headers(), to_webhook=False)


def test_a_request_naming_both_webhook_urls_may_ask_for_the_webhook() -> None:
    check_delivery(_headers(WEBHOOK_URL, WEBHOOK_EVENTS_URL), to_webhook=True)


@pytest.mark.parametrize(
    "names", [(WEBHOOK_URL,), (WEBHOOK_EVENTS_URL,), (WEBHOOK_URL, WEBHOOK_EVENTS_URL)]
)
def test_a_request_naming_a_webhook_url_may_not_ask_for_the_file(names: tuple[str, ...]) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate_async\(\)"):
        check_delivery(_headers(*names), to_webhook=False)


@pytest.mark.parametrize("names", [(), (WEBHOOK_URL,), (WEBHOOK_EVENTS_URL,)])
def test_a_request_naming_no_whole_webhook_may_not_ask_for_one(names: tuple[str, ...]) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"generate\(\)"):
        check_delivery(_headers(*names), to_webhook=True)


_PLAIN = WebhookConfiguration("https://plain.test/file", "https://plain.test/events")
_FULL = WebhookConfiguration(
    "https://full.test/file",
    "https://full.test/events",
    method=HttpMethod.PUT,
    extra_http_headers={"Authorization": "Bearer planted"},
)


def _named(webhook: WebhookConfiguration) -> HeadersBag:
    """Headers naming ``webhook`` by configuration, under ``hook``, in each of its places."""
    named = NamedWebhook("hook", WebhookConfigurationRegistry({"hook": webhook}))
    headers = HeadersBag()
    for header in (WEBHOOK_URL, WEBHOOK_EVENTS_URL, WEBHOOK_METHOD, WEBHOOK_EXTRA_HTTP_HEADERS):
        headers.set(header, named)
    return headers


def test_a_request_naming_a_webhook_by_configuration_may_ask_for_the_webhook() -> None:
    headers = _named(_PLAIN)

    check_delivery(headers, to_webhook=True)


@pytest.mark.anyio
async def test_a_named_webhook_read_takes_the_place_of_its_name() -> None:
    headers = _named(_FULL)

    await read_named_webhook(headers)

    assert headers.all() == {
        WEBHOOK_URL: "https://full.test/file",
        WEBHOOK_EVENTS_URL: "https://full.test/events",
        WEBHOOK_METHOD: HttpMethod.PUT,
        WEBHOOK_EXTRA_HTTP_HEADERS: {"Authorization": "Bearer planted"},
    }


@pytest.mark.anyio
async def test_what_a_named_webhook_leaves_out_is_left_out() -> None:
    headers = _named(_PLAIN)

    await read_named_webhook(headers)

    assert list(headers.all()) == [WEBHOOK_URL, WEBHOOK_EVENTS_URL]


@pytest.mark.anyio
async def test_a_header_given_after_the_name_is_kept() -> None:
    headers = _named(_FULL)
    headers.set(WEBHOOK_URL, "https://elsewhere.test/file")

    await read_named_webhook(headers)

    assert headers.get(WEBHOOK_URL) == "https://elsewhere.test/file"


@pytest.mark.anyio
async def test_headers_naming_no_webhook_by_configuration_are_left_as_they_are() -> None:
    headers = _headers(WEBHOOK_URL, WEBHOOK_EVENTS_URL)

    await read_named_webhook(headers)

    assert headers.all() == {
        WEBHOOK_URL: "https://hooks.example.com",
        WEBHOOK_EVENTS_URL: "https://hooks.example.com",
    }


def test_headers_naming_a_webhook_not_read_yet_cannot_be_written_out() -> None:
    headers = _named(_PLAIN)

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'hook'.*generate_async\(\)"):
        refuse_unread_webhook(headers)


def test_headers_naming_every_webhook_by_its_urls_can_be_written_out() -> None:
    refuse_unread_webhook(_headers(WEBHOOK_URL, WEBHOOK_EVENTS_URL))
