from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.data_collector._masking import MASK, masked_fields, masked_headers


@pytest.mark.parametrize(
    "name", ["userPassword", "ownerPassword", "password", "certificatePassword", "key"]
)
def test_a_password_or_a_key_is_masked(name: str) -> None:
    assert masked_fields({name: "planted"}) == {name: MASK}


@pytest.mark.parametrize("name", ["cookies", "extraHttpHeaders"])
def test_cookies_and_extra_headers_are_masked_whole(name: str) -> None:
    sent = '[{"name":"session","value":"planted","domain":"shop.test"}]'

    assert masked_fields({name: sent}) == {name: MASK}


def test_a_field_name_is_read_whatever_its_case() -> None:
    assert masked_fields({"USERPASSWORD": "planted", "Cookies": "[]"}) == {
        "USERPASSWORD": MASK,
        "Cookies": MASK,
    }


def test_a_json_field_is_shown_parsed_with_its_credentials_masked() -> None:
    stages = (
        '[{"op":"encrypt","userPassword":"planted"},'
        '{"op":"sign","certificate":"signer.p12","certificatePassword":"planted"}]'
    )

    assert masked_fields({"stages": stages}) == {
        "stages": [
            {"op": "encrypt", "userPassword": MASK},
            {"op": "sign", "certificate": "signer.p12", "certificatePassword": MASK},
        ]
    }


def test_the_numbers_booleans_and_nulls_of_a_json_field_are_kept() -> None:
    sent = '{"Pages":3,"Scale":1.5,"Marked":true,"Author":null}'

    assert masked_fields({"metadata": sent}) == {
        "metadata": {"Pages": 3, "Scale": 1.5, "Marked": True, "Author": None}
    }


def test_the_headers_of_a_download_are_masked() -> None:
    sent = '[{"url":"https://files.test/a.pdf","extraHttpHeaders":{"Authorization":"planted"}}]'

    assert masked_fields({"downloadFrom": sent}) == {
        "downloadFrom": [{"url": "https://files.test/a.pdf", "extraHttpHeaders": MASK}]
    }


@pytest.mark.parametrize("sent", ["8.5in", "8.5", "true", '"quoted"', "{draft}", "[1"])
def test_any_other_text_is_shown_as_it_was_sent(sent: str) -> None:
    assert masked_fields({"paperWidth": sent}) == {"paperWidth": sent}


def test_files_are_shown_by_name_and_never_by_content() -> None:
    files = (MultipartFile(b"planted", "a.pdf"), MultipartFile(b"planted", "signer.key"))

    assert masked_fields({"files": files}) == {"files": ["a.pdf", "signer.key"]}


def test_fields_keep_the_order_they_were_sent_in() -> None:
    shown = masked_fields({"url": "https://shop.test", "landscape": "true", "scale": "1.5"})

    assert list(shown) == ["url", "landscape", "scale"]


def test_the_password_of_a_page_s_url_is_masked() -> None:
    assert masked_fields({"url": "https://ann:planted@shop.test/invoice?id=7#top"}) == {
        "url": f"https://ann:{MASK}@shop.test/invoice?id=7#top"
    }


def test_the_password_of_a_download_s_url_is_masked() -> None:
    sent = '[{"url":"https://ann:planted@files.test/a.pdf"}]'

    assert masked_fields({"downloadFrom": sent}) == {
        "downloadFrom": [{"url": f"https://ann:{MASK}@files.test/a.pdf"}]
    }


def test_the_password_of_a_webhook_s_url_is_masked() -> None:
    headers = {"Gotenberg-Webhook-Url": "https://hook:pl@nted@hooks.test:8443/done"}

    assert masked_headers(headers) == [
        f"Gotenberg-Webhook-Url: https://hook:{MASK}@hooks.test:8443/done"
    ]


def test_a_user_without_a_password_is_masked_whole() -> None:
    assert masked_fields({"url": "https://planted@shop.test/invoice"}) == {
        "url": f"https://{MASK}@shop.test/invoice"
    }


@pytest.mark.parametrize(
    "url",
    ["https://shop.test/invoice", "http://[::1", "not a url"],
    ids=["no user", "unreadable", "text"],
)
def test_a_url_without_a_credential_is_shown_as_it_was_sent(url: str) -> None:
    assert masked_fields({"url": url}) == {"url": url}


def test_the_extra_headers_of_a_webhook_are_masked() -> None:
    headers = {
        "Gotenberg-Webhook-Url": "https://hook.test/ok",
        "Gotenberg-Webhook-Extra-Http-Headers": '{"Authorization":"planted"}',
    }

    assert masked_headers(headers) == [
        "Gotenberg-Webhook-Url: https://hook.test/ok",
        f"Gotenberg-Webhook-Extra-Http-Headers: {MASK}",
    ]


@pytest.mark.parametrize("name", ["Authorization", "X-Api-Key", "X-Auth-Token", "cookie"])
def test_a_credential_header_is_masked(name: str) -> None:
    assert masked_headers({name: "planted"}) == [f"{name}: {MASK}"]


def test_any_other_header_is_shown_as_it_was_sent() -> None:
    assert masked_headers({"Gotenberg-Output-Filename": "invoice"}) == [
        "Gotenberg-Output-Filename: invoice"
    ]
