from __future__ import annotations

import json
from typing import Final

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.enumeration import CookieSameSite
from xtr_gotenberg.value_object import Cookie

_SESSION: Final = Cookie(
    "session", "s3cret", "app.example.com", secure=True, same_site=CookieSameSite.LAX
)
_LOCALE: Final = Cookie("locale", "fr", "app.example.com", path="/")


def test_cookies_are_sent_as_one_json_array_in_the_order_given() -> None:
    payload = chromium_builder().cookies(_SESSION, _LOCALE).build_payload()

    assert json.loads(str(payload.body["cookies"])) == [_SESSION.to_json(), _LOCALE.to_json()]


def test_cookies_given_again_take_the_place_of_those_given_before() -> None:
    payload = chromium_builder().cookies(_SESSION).cookies(_LOCALE).build_payload()

    assert json.loads(str(payload.body["cookies"])) == [_LOCALE.to_json()]


def test_no_cookie_given_sends_none() -> None:
    payload = chromium_builder().cookies(_SESSION).cookies().build_payload()

    assert payload.body == {}


def test_cookies_are_an_option_an_application_may_configure() -> None:
    node = ChromiumBuilder.configuration_nodes()["cookies"]

    assert (node.value_type, node.variadic) == (Cookie, True)


def test_cookies_hand_back_the_builder() -> None:
    builder = chromium_builder()

    assert builder.cookies(_SESSION) is builder
