from __future__ import annotations

import pytest

from xtr_gotenberg._url_masking import MASK, masked_urls


def test_the_password_of_a_url_is_masked_and_its_user_kept() -> None:
    assert masked_urls("https://ann:planted@shop.test/invoice?id=7#top") == (
        f"https://ann:{MASK}@shop.test/invoice?id=7#top"
    )


def test_a_user_without_a_password_is_masked_whole() -> None:
    assert masked_urls("https://planted@shop.test/invoice") == f"https://{MASK}@shop.test/invoice"


def test_a_password_holding_an_at_sign_is_masked_up_to_the_last_one() -> None:
    assert masked_urls("https://hook:pl@nted@hooks.test:8443/done") == (
        f"https://hook:{MASK}@hooks.test:8443/done"
    )


def test_every_url_a_text_quotes_is_masked() -> None:
    said = (
        "Unable to download file from 'http://dl:planted@files.test:9/x.pdf': the host could "
        "not be reached; tried https://planted@mirror.test/x.pdf too"
    )

    assert masked_urls(said) == (
        f"Unable to download file from 'http://dl:{MASK}@files.test:9/x.pdf': the host could "
        f"not be reached; tried https://{MASK}@mirror.test/x.pdf too"
    )


@pytest.mark.parametrize(
    "text",
    [
        "https://shop.test/invoice",
        "https://shop.test/search?q=a@b",
        "http://[::1",
        "mailto:ops@shop.test",
        "write to ops@shop.test",
        "http://@shop.test/",
        "not a url",
    ],
    ids=["no user", "an at sign past the host", "unreadable", "mailto", "mail", "empty", "text"],
)
def test_a_text_holding_no_credential_is_kept_as_it_is(text: str) -> None:
    assert masked_urls(text) == text
