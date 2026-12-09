"""Options a ceremony issued, kept until its response comes back."""

from __future__ import annotations

import datetime
import json
from typing import cast

import pytest

from tests.support.ceremonies import CHALLENGE
from tests.support.records import EARLIER, HANDLE
from tests.unit.options_storage._items import ISSUED_AT, a_login_item, a_registration_item
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.options_storage.options_item import OptionsItem


def test_an_item_lives_as_long_as_its_options_give_the_browser() -> None:
    assert a_login_item(timeout=120_000).expires_at == ISSUED_AT + datetime.timedelta(minutes=2)


def test_options_giving_the_browser_no_timeout_live_five_minutes() -> None:
    item = a_login_item(timeout=None)

    assert item.expires_at == ISSUED_AT + datetime.timedelta(minutes=5)


@pytest.mark.parametrize("timeout", [29_999, 600_001])
def test_a_lifetime_outside_half_a_minute_to_ten_minutes_is_refused(timeout: int) -> None:
    with pytest.raises(InvalidDataError, match="timeout"):
        _ = a_login_item(timeout=timeout)


@pytest.mark.parametrize("timeout", [30_000, 600_000])
def test_the_bounds_themselves_are_allowed(timeout: int) -> None:
    assert a_login_item(timeout=timeout).expires_at > ISSUED_AT


def test_an_item_is_live_until_its_end_and_expired_from_it() -> None:
    item = a_login_item()

    assert not item.is_expired(item.expires_at - datetime.timedelta(microseconds=1))
    assert item.is_expired(item.expires_at)


def _through_json(item: OptionsItem) -> object:
    return cast("object", json.loads(json.dumps(item.to_json())))


def test_registration_options_and_their_user_survive_the_codec() -> None:
    item = a_registration_item()

    read = OptionsItem.from_json(_through_json(item))

    assert read.options == item.options
    assert read.scope == "firewall:main:registration"
    assert read.expires_at == item.expires_at
    assert read.user_entity is not None
    assert read.user_entity.get_user_handle() == HANDLE
    assert (read.user_entity.get_realm(), read.user_entity.get_user_identifier()) == (
        "default",
        "ada",
    )
    assert read.user_entity.get_display_name() == "Ada"
    assert read.user_entity.get_created_at() == EARLIER


def test_sign_in_options_without_a_user_survive_the_codec() -> None:
    item = a_login_item()

    read = OptionsItem.from_json(_through_json(item))

    assert read == item


def test_the_bytes_are_written_as_base64url_text() -> None:
    document = a_registration_item().to_json()

    written = json.dumps(document)

    assert base64url(CHALLENGE) in written
    assert base64url(HANDLE) in written


def _with(document: dict[str, object], **members: object) -> dict[str, object]:
    return {**document, **members}


def _naive_expiry() -> dict[str, object]:
    return _with(a_login_item().to_json(), expiresAt="2026-03-01T12:00:00")


def _placeholder_user() -> dict[str, object]:
    document = a_registration_item().to_json()
    user = document["userEntity"]
    assert isinstance(user, dict)
    members = cast("dict[str, object]", user)
    return _with(document, userEntity={**members, "userHandle": base64url(PLACEHOLDER_USER_HANDLE)})


@pytest.mark.parametrize(
    "document",
    [
        "not an item",
        _with(a_login_item().to_json(), type="other"),
        _with(a_login_item().to_json(), expiresAt="soon"),
        _naive_expiry(),
        _with(a_login_item().to_json(), userEntity="ada"),
        _placeholder_user(),
    ],
    ids=[
        "text",
        "unknown-type",
        "unreadable-expiry",
        "naive-expiry",
        "user-not-object",
        "placeholder",
    ],
)
def test_a_document_that_is_no_item_is_refused(document: object) -> None:
    with pytest.raises(InvalidDataError):
        _ = OptionsItem.from_json(document)
