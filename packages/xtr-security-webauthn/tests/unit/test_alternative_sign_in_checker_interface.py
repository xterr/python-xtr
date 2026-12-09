"""What tells whether a user can still sign in once their last passkey is gone."""

from __future__ import annotations

from typing import final

from xtr_security_core.user.user_interface import UserInterface

from xtr_security_webauthn.alternative_sign_in_checker_interface import (
    AlternativeSignInCheckerInterface,
)


@final
class _LoginLinks:
    async def can_sign_in_without_passkeys(self, user: UserInterface, realm: str) -> bool:
        del user, realm
        return True


def test_a_class_answering_the_question_satisfies_it() -> None:
    assert isinstance(_LoginLinks(), AlternativeSignInCheckerInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), AlternativeSignInCheckerInterface)
