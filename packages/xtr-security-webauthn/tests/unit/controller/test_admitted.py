"""A request a passkey route admitted, and what it may act for."""

from __future__ import annotations

import dataclasses

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)

from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall
from xtr_security_webauthn.controller._admitted import Admitted


def _admitted(session: Session | None = None) -> Admitted:
    user = InMemoryUser("ada")
    token = PostAuthenticationToken(user, "main", [])
    return Admitted(user, token, WebauthnFirewall("main", "default", "default", "default"), session)


def test_it_keeps_who_acts_and_on_which_firewall() -> None:
    user = InMemoryUser("ada")
    token = PostAuthenticationToken(user, "main", [])
    firewall = WebauthnFirewall("main", "default", "default", "default")
    session = Session(MemorySessionStorage())

    admitted = Admitted(user, token, firewall, session)

    assert (admitted.user, admitted.token, admitted.firewall) == (user, token, firewall)
    assert admitted.session is session


def test_a_firewall_keeping_no_session_is_admitted_with_none() -> None:
    assert _admitted().session is None


def test_it_is_fixed_once_made() -> None:
    admitted = _admitted()

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(admitted, "session", Session(MemorySessionStorage()))  # noqa: B010 -- the frozen write under test, refused by type checkers when written plainly
