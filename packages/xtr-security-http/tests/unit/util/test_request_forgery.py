"""Telling a request the user's own page sent from one a foreign page forged."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_csrf import CsrfTokenManager, SessionTokenStorage

from tests.support.messages import make_message
from xtr_security_http.util.request_forgery import DEFAULT_CSRF_HEADER, is_unforged

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_csrf import CsrfTokenManagerInterface

pytestmark = pytest.mark.anyio

_TOKEN_ID = "factor_change"  # noqa: S105 -- the id a token is minted under, not a secret
_FORM = "application/x-www-form-urlencoded"
_JSON = "application/json"


async def _minted(
    *,
    media_type: str = _FORM,
    fields: Mapping[str, object] | None = None,
    body: bytes | None = None,
) -> tuple[ServerRequestInterface, CsrfTokenManager, str]:
    """Return a submission, a manager over a session of its own, and a token it minted."""
    request = make_message(
        method="POST",
        path="/account/factors",
        headers={"Content-Type": media_type},
        body=body,
        parsed_body=None if fields is None else dict(fields),
    )
    manager = CsrfTokenManager(SessionTokenStorage(Session(MemorySessionStorage())))
    return request, manager, (await manager.get_token(_TOKEN_ID)).get_value()


async def _unforged(
    request: ServerRequestInterface,
    manager: CsrfTokenManagerInterface | None,
    *,
    token_id: str | None = _TOKEN_ID,
) -> bool:
    return await is_unforged(
        request,
        manager,
        token_id=token_id,
        parameter="_csrf_token",
        header=DEFAULT_CSRF_HEADER,
    )


def test_a_script_sends_its_token_in_the_x_csrf_token_header_by_default() -> None:
    assert DEFAULT_CSRF_HEADER == "X-CSRF-Token"


async def test_a_form_carrying_the_token_it_was_given_is_unforged() -> None:
    request, manager, token = await _minted()

    assert await _unforged(request.with_parsed_body({"_csrf_token": token}), manager)


async def test_a_header_carrying_the_token_is_unforged() -> None:
    request, manager, token = await _minted()

    assert await _unforged(request.with_header(DEFAULT_CSRF_HEADER, token), manager)


async def test_a_form_carrying_no_token_is_forged() -> None:
    request, manager, _ = await _minted(fields={})

    assert not await _unforged(request, manager)


async def test_a_form_carrying_a_wrong_token_is_forged() -> None:
    request, manager, _ = await _minted(fields={"_csrf_token": "not-the-token"})

    assert not await _unforged(request, manager)


async def test_a_token_that_is_not_text_is_forged() -> None:
    request, manager, _ = await _minted(fields={"_csrf_token": ["a", "b"]})

    assert not await _unforged(request, manager)


async def test_a_header_is_checked_never_trusted_for_being_there() -> None:
    request, manager, _ = await _minted()

    assert not await _unforged(request.with_header(DEFAULT_CSRF_HEADER, "anything"), manager)


async def test_a_header_token_is_validated_like_a_form_token() -> None:
    request, manager, token = await _minted(fields={"_csrf_token": "not-the-token"})

    assert await _unforged(request.with_header(DEFAULT_CSRF_HEADER, token), manager)


async def test_a_token_minted_under_another_id_is_forged() -> None:
    request, manager, _ = await _minted()
    other = (await manager.get_token("authenticate")).get_value()

    assert not await _unforged(request.with_parsed_body({"_csrf_token": other}), manager)


async def test_an_exactly_json_body_is_unforged_without_a_token() -> None:
    request, manager, _ = await _minted(media_type=_JSON, fields={})

    assert await _unforged(request, manager)


async def test_json_with_a_charset_is_unforged() -> None:
    request, _, _ = await _minted(media_type="application/json; charset=utf-8", fields={})

    assert await _unforged(request, None, token_id=None)


async def test_json_is_told_by_its_media_type_alone_whatever_its_case_and_parameters() -> None:
    request, _, _ = await _minted(media_type="Application/Json; charset=utf-8", fields={})

    assert await _unforged(request, None, token_id=None)


async def test_a_json_body_sent_as_plain_text_is_forged() -> None:
    request, manager, _ = await _minted(
        media_type="text/plain; charset=json",
        body=b'{"label": "work laptop"}',
    )

    assert not await _unforged(request, manager)


@pytest.mark.parametrize(
    "media_type",
    [
        "text/plain",
        "text/plain; charset=json",
        "multipart/form-data; boundary=json",
        "application/problem+json",
        "application/x-json",
    ],
)
async def test_a_body_merely_mentioning_json_is_forged_without_a_token(media_type: str) -> None:
    request, manager, _ = await _minted(media_type=media_type, fields={"code": "123456"})

    assert not await _unforged(request, manager)


async def test_with_no_token_manager_only_json_is_unforged() -> None:
    request, _, token = await _minted(fields={})

    assert not await _unforged(request.with_parsed_body({"_csrf_token": token}), None)
    assert not await _unforged(request.with_header(DEFAULT_CSRF_HEADER, token), None)


async def test_a_form_carrying_no_token_id_cannot_be_unforged() -> None:
    request, manager, token = await _minted()

    assert not await _unforged(
        request.with_parsed_body({"_csrf_token": token}),
        manager,
        token_id=None,
    )
