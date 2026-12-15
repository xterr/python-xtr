from __future__ import annotations

import pytest

from xtr_gotenberg.builder import HeadersBag
from xtr_gotenberg.builder._webhook_delivery import (
    WEBHOOK_EVENTS_URL,
    WEBHOOK_URL,
    check_delivery,
)
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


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
