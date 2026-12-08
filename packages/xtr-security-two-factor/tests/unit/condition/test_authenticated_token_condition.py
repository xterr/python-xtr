"""Starting a second step only after a first factor of the kinds that ask for one."""

from __future__ import annotations

from typing import final

import pytest
from xtr_security_core.authentication.token.pre_authenticated_token import PreAuthenticatedToken
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)

from tests.support.sign_in import a_context, a_first_factor_token, a_user
from xtr_security_two_factor.condition.authenticated_token_condition import (
    AuthenticatedTokenCondition,
)

pytestmark = pytest.mark.anyio


@final
class _BearerToken(PostAuthenticationToken):
    """A post-authentication token's subclass, as a bearer credential's authenticator creates."""


async def test_a_password_sign_in_goes_through_a_second_step() -> None:
    context = a_context(a_first_factor_token())

    assert await AuthenticatedTokenCondition().should_perform_two_factor_authentication(context)


async def test_a_sign_in_by_another_interactive_authenticator_goes_through_it() -> None:
    user = a_user()
    context = a_context(PostAuthenticationToken(user, "main", user.get_roles()))

    assert await AuthenticatedTokenCondition().should_perform_two_factor_authentication(context)


async def test_a_remembered_sign_in_does_not() -> None:
    context = a_context(RememberMeToken(a_user(), "main"))

    assert not await AuthenticatedTokenCondition().should_perform_two_factor_authentication(
        context,
    )


async def test_a_sign_in_the_server_authenticated_does_not() -> None:
    user = a_user()
    context = a_context(PreAuthenticatedToken(user, "main", user.get_roles()))

    assert not await AuthenticatedTokenCondition().should_perform_two_factor_authentication(
        context,
    )


async def test_a_token_deriving_from_a_listed_one_does_not() -> None:
    """A bearer credential's token derives from a listed one, and an API client answers no form."""
    user = a_user()
    token = _BearerToken(user, "main", user.get_roles())

    assert not await AuthenticatedTokenCondition().should_perform_two_factor_authentication(
        a_context(token),
    )


async def test_an_application_names_the_tokens_its_second_step_follows() -> None:
    condition = AuthenticatedTokenCondition([RememberMeToken])

    assert await condition.should_perform_two_factor_authentication(
        a_context(RememberMeToken(a_user(), "main")),
    )


def test_by_default_it_follows_a_password_and_every_other_interactive_sign_in() -> None:
    followed = AuthenticatedTokenCondition.DEFAULT_SECURITY_TOKENS

    assert followed == (UsernamePasswordToken, PostAuthenticationToken)
