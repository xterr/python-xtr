from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.webhook import WebhookConfiguration

_FILE = "https://hooks.example.com/file"
_EVENTS = "https://hooks.example.com/events"


def test_it_holds_both_urls_and_nothing_else_unless_told() -> None:
    configuration = WebhookConfiguration(_FILE, _EVENTS)

    assert (
        configuration.success_url,
        configuration.events_url,
        configuration.method,
        dict(configuration.extra_http_headers),
    ) == (_FILE, _EVENTS, None, {})


def test_it_holds_the_method_and_the_extra_headers_it_is_given() -> None:
    configuration = WebhookConfiguration(
        _FILE, _EVENTS, method=HttpMethod.PUT, extra_http_headers={"X-Job": "42"}
    )

    assert (configuration.method, dict(configuration.extra_http_headers)) == (
        HttpMethod.PUT,
        {"X-Job": "42"},
    )


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "hooks.example.com/file",
        "/file",
        "ftp://hooks.example.com/file",
        "http://",
        "https://hooks.exämple.com/file",
        "https://hooks.example.com/a file",
        "https://hooks.example.com/file\r\nX-Injected: 1",
    ],
)
def test_a_success_url_gotenberg_cannot_be_sent_is_refused_naming_it(url: str) -> None:
    with pytest.raises(WebhookConfigurationError, match="success URL"):
        _ = WebhookConfiguration(url, _EVENTS)


@pytest.mark.parametrize("url", ["", "events", "mailto:ops@example.com"])
def test_an_events_url_gotenberg_cannot_be_sent_is_refused_naming_it(url: str) -> None:
    with pytest.raises(WebhookConfigurationError, match="events URL"):
        _ = WebhookConfiguration(_FILE, url)


@pytest.mark.parametrize("url", ["http://localhost:8000/file", "HTTPS://hooks.example.com/f?a=1"])
def test_any_absolute_http_or_https_url_is_taken(url: str) -> None:
    assert WebhookConfiguration(url, url).success_url == url


def test_its_extra_headers_are_kept_out_of_its_repr() -> None:
    configuration = WebhookConfiguration(
        _FILE, _EVENTS, extra_http_headers={"Authorization": "Bearer planted"}
    )

    assert "planted" not in repr(configuration)


def test_a_refused_url_is_named_without_its_credential() -> None:
    with pytest.raises(WebhookConfigurationError, match="success URL") as refused:
        _ = WebhookConfiguration("ftp://hook:planted@hooks.example.com/file", _EVENTS)

    assert "planted" not in str(refused.value)
    assert "hooks.example.com/file" in str(refused.value)
