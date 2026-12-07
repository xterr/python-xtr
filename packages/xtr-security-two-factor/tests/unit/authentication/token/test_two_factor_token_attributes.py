"""The marks the second step leaves on a token, by name."""

from __future__ import annotations

import json

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)


def test_the_marks_are_named_apart() -> None:
    assert TwoFactorTokenAttributes.COMPLETE != TwoFactorTokenAttributes.USE_REMEMBER_ME


def test_the_marks_keep_the_names_sessions_already_carry() -> None:
    """A session written before a deploy is read after it, so the names never move."""
    assert TwoFactorTokenAttributes.COMPLETE == "2fa_complete"
    assert TwoFactorTokenAttributes.USE_REMEMBER_ME == "use_remember_me"


def test_a_token_marked_keeps_its_marks_through_json() -> None:
    token = a_first_factor_token()
    token.set_attribute(TwoFactorTokenAttributes.COMPLETE, value=True)
    token.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)
    attributes = dict(token.get_attributes())

    assert json.loads(json.dumps(attributes)) == attributes
