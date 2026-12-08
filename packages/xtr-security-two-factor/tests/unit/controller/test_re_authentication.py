"""Asking a sign-in too old to change the factors to sign in again."""

from __future__ import annotations

import json
from typing import cast

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util.target_path import get_target_path

from tests.support.enrollments import a_response
from tests.support.sign_in import a_first_factor_token, a_user
from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.controller._admitted import Admitted
from xtr_security_two_factor.controller._re_authentication import sign_in_again

pytestmark = pytest.mark.anyio


def _admitted(session: Session, *, as_json: bool) -> Admitted:
    return Admitted(
        a_user(),
        a_first_factor_token(),
        TwoFactorFirewall("main", "default"),
        as_json=as_json,
        session=session,
    )


async def test_a_client_speaking_json_is_told_to_sign_in_again_and_its_session_marked() -> None:
    session = Session(MemorySessionStorage())

    answered = await sign_in_again(
        _admitted(session, as_json=True),
        a_response(),
        page="/account/two-factor",
        translator=None,
    )

    document = cast("dict[str, object]", json.loads(await answered.get_body().get_contents()))
    assert (answered.get_status_code(), document["error"]) == (403, "reauthentication_required")
    assert await session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE) == (
        "IS_AUTHENTICATED_RECENTLY"
    )


async def test_a_form_is_denied_as_a_recency_rule_denies_it_and_comes_back_to_the_page() -> None:
    session = Session(MemorySessionStorage())

    with pytest.raises(AccessDeniedError) as denied:
        _ = await sign_in_again(
            _admitted(session, as_json=False),
            a_response(),
            page="/account/two-factor",
            translator=None,
        )

    assert tuple(denied.value.attributes) == ("IS_AUTHENTICATED_RECENTLY",)
    assert await get_target_path(session, "main") == "/account/two-factor"
    assert await session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE) == (
        "IS_AUTHENTICATED_RECENTLY"
    )
