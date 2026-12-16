from __future__ import annotations

import pytest
from xtr_dependency_injection import env

from xtr_gotenberg.bundle import WebhookConfig
from xtr_gotenberg.enumeration import HttpMethod
from xtr_gotenberg.exception import WebhookConfigurationError
from xtr_gotenberg.webhook import WebhookConfiguration

_FILE = "https://hooks.example.com/file"
_EVENTS = "https://hooks.example.com/events"
_PLANTED = "Bearer planted-secret"


def test_it_holds_both_urls_and_nothing_else_unless_told() -> None:
    config = WebhookConfig(_FILE, _EVENTS)

    assert (
        config.success_url,
        config.events_url,
        config.method,
        dict(config.extra_http_headers),
    ) == (
        _FILE,
        _EVENTS,
        None,
        {},
    )


def test_it_is_the_webhook_a_builder_names() -> None:
    config = WebhookConfig(
        _FILE, _EVENTS, method=HttpMethod.PUT, extra_http_headers={"Authorization": _PLANTED}
    )

    assert config.to_webhook_configuration() == WebhookConfiguration(
        _FILE, _EVENTS, method=HttpMethod.PUT, extra_http_headers={"Authorization": _PLANTED}
    )


def test_its_extra_headers_are_kept_out_of_its_repr() -> None:
    config = WebhookConfig(_FILE, _EVENTS, extra_http_headers={"Authorization": _PLANTED})

    assert _PLANTED not in repr(config)


@pytest.mark.parametrize(
    ("success_url", "events_url", "role"),
    [("hooks.example.com/file", _EVENTS, "success"), (_FILE, "ftp://hooks.example.com", "events")],
)
def test_a_url_gotenberg_cannot_be_sent_is_refused_as_the_configuration_is_made(
    success_url: str, events_url: str, role: str
) -> None:
    with pytest.raises(WebhookConfigurationError, match=f"{role} URL"):
        _ = WebhookConfig(success_url, events_url)


def test_urls_read_from_the_environment_later_are_checked_once_read() -> None:
    config = WebhookConfig(env("GOTENBERG_WEBHOOK_URL"), env("GOTENBERG_WEBHOOK_EVENTS_URL"))

    assert (config.success_url, config.events_url) == (
        env("GOTENBERG_WEBHOOK_URL"),
        env("GOTENBERG_WEBHOOK_EVENTS_URL"),
    )
