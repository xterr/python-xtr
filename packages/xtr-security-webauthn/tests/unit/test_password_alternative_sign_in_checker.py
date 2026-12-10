"""A user can sign in without passkeys when they hold a password."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from xtr_security_core.user.in_memory_user import InMemoryUser

from xtr_security_webauthn.alternative_sign_in_checker_interface import (
    AlternativeSignInCheckerInterface,
)
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio


@final
class _PasswordlessUser:
    """A user that holds no password at all: not a password user."""

    def get_roles(self) -> Sequence[str]:
        return ()

    def get_user_identifier(self) -> str:
        return "ada"


def test_it_is_the_question_answered() -> None:
    assert isinstance(PasswordAlternativeSignInChecker(), AlternativeSignInCheckerInterface)


async def test_a_user_holding_a_password_can_sign_in_without_passkeys() -> None:
    user = InMemoryUser("ada", "hashed-password")

    assert await PasswordAlternativeSignInChecker().can_sign_in_without_passkeys(user, "default")


@pytest.mark.parametrize("password", [None, ""])
async def test_a_password_user_holding_none_cannot(password: str | None) -> None:
    user = InMemoryUser("ada", password)

    assert not await PasswordAlternativeSignInChecker().can_sign_in_without_passkeys(
        user, "default"
    )


async def test_a_user_of_no_password_kind_cannot() -> None:
    checker = PasswordAlternativeSignInChecker()

    assert not await checker.can_sign_in_without_passkeys(_PasswordlessUser(), "default")
