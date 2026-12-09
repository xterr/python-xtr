"""Tokens for the voter tests: a passkey sign-in's, and others."""

from __future__ import annotations

from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authenticator.token.post_authentication_token import PostAuthenticationToken

from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)

__all__ = ["a_passkey_token", "a_password_token"]


def a_password_token() -> PostAuthenticationToken:
    """Return a sign-in's token carrying none of the passkey marks."""
    return PostAuthenticationToken(InMemoryUser("ada"), "main", [])


def a_passkey_token(*, present: bool = True, verified: bool = True) -> PostAuthenticationToken:
    """Return a passkey sign-in's token, the user present and verified as asked."""
    token = a_password_token()
    token.set_attribute(WebauthnTokenAttributes.USER_PRESENT, present)
    token.set_attribute(WebauthnTokenAttributes.USER_VERIFIED, verified)
    return token
