"""The two random halves of a trusted browser's cookie, and the keyed hash of the second."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.trusted_device._trust_token import (
    cookie_value,
    draw_selector,
    draw_validator,
    keyed_hash,
    parse_cookie_value,
)


def test_a_cookie_reads_back_as_its_two_halves() -> None:
    selector, validator = draw_selector(), draw_validator()

    assert parse_cookie_value(cookie_value(selector, validator)) == (selector, validator)


def test_the_halves_are_fresh_every_time() -> None:
    assert draw_selector() != draw_selector()
    assert draw_validator() != draw_validator()


def test_the_halves_are_unpadded_base64url_of_16_and_32_bytes() -> None:
    assert len(draw_selector()) == 22
    assert len(draw_validator()) == 43


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "no-separator",
        "a.b.c",
        f"{'A' * 22}.short",
        f"short.{'A' * 43}",
        f"{'A' * 21}+.{'A' * 43}",
        f"{'é' * 22}.{'A' * 43}",
        f"{'A' * 21}B.{'A' * 43}",
    ],
    ids=[
        "none",
        "empty",
        "one-half",
        "three-halves",
        "short-validator",
        "short-selector",
        "not-base64url",
        "not-ascii",
        "not-canonical",
    ],
)
def test_a_value_not_written_here_reads_as_none(value: str | None) -> None:
    assert parse_cookie_value(value) is None


def test_the_hash_is_keyed() -> None:
    assert keyed_hash("one", "s", "default", "ada", "v") != keyed_hash(
        "two", "s", "default", "ada", "v"
    )


@pytest.mark.parametrize(
    "other",
    [("t", "default", "ada"), ("s", "staff", "ada"), ("s", "default", "eve")],
    ids=["selector", "realm", "user"],
)
def test_the_hash_is_bound_to_the_browser_realm_and_user(other: tuple[str, str, str]) -> None:
    assert keyed_hash("k", *other, "v") != keyed_hash("k", "s", "default", "ada", "v")
