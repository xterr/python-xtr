from __future__ import annotations

from xtr_gotenberg.exception import GotenbergRuntimeError, WebhookConfigurationError


def test_it_is_a_runtime_error_of_this_package() -> None:
    assert issubclass(WebhookConfigurationError, GotenbergRuntimeError)


def test_it_carries_the_message_it_is_given() -> None:
    assert str(WebhookConfigurationError('no webhook is named "invoices"')) == (
        'no webhook is named "invoices"'
    )
