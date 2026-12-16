from __future__ import annotations

import json

import pytest

from xtr_gotenberg.enumeration import CookieSameSite
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import Cookie


def test_a_cookie_with_only_what_it_needs_sends_its_flags_off() -> None:
    cookie = Cookie("session", "abc", "example.com")

    assert cookie.to_json() == {
        "name": "session",
        "value": "abc",
        "domain": "example.com",
        "secure": False,
        "httpOnly": False,
    }


def test_every_attribute_it_is_given_is_sent_under_the_key_chromium_reads() -> None:
    cookie = Cookie(
        "session",
        "abc",
        "example.com",
        path="/app",
        secure=True,
        http_only=True,
        same_site=CookieSameSite.LAX,
    )

    assert cookie.to_json() == {
        "name": "session",
        "value": "abc",
        "domain": "example.com",
        "secure": True,
        "httpOnly": True,
        "path": "/app",
        "sameSite": "Lax",
    }


def test_its_json_encodes_as_is() -> None:
    cookie = Cookie("session", "abc", "example.com", same_site=CookieSameSite.STRICT)

    assert json.loads(json.dumps(cookie.to_json())) == cookie.to_json()


@pytest.mark.parametrize(
    ("name", "value", "domain", "blank"),
    [
        (" ", "s3cret", "example.com", "name"),
        ("session", "", "example.com", "value"),
        ("session", "s3cret", "  ", "domain"),
    ],
)
def test_it_refuses_a_blank_name_value_or_domain_naming_which(
    name: str, value: str, domain: str, blank: str
) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"blank: {blank}$"):
        _ = Cookie(name, value, domain)


def test_a_refusal_never_shows_the_cookie_value() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refused:
        _ = Cookie("session", "s3cret", "")

    assert "s3cret" not in str(refused.value)


def test_its_value_is_kept_out_of_its_repr() -> None:
    assert "planted" not in repr(Cookie("session", "planted", "shop.test"))
