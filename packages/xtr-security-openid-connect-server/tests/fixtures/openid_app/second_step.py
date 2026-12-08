"""A second step after the password, for the end-user who has one to take.

Where the prompt is decided, ``carol``'s sign-in does not end with her
password: once it is proven, her form login's token is replaced by one of a
sign-in still in progress, the way a package adding a second factor holds a
sign-in until its code is given, and the deployment's trust resolver is one
answering that such a token is authenticated and no more. Nothing here takes
the second step: what the prompt step decides about a sign-in in progress is
decided before one would be.

A login naming ``ONE_TIME_PASSWORD_PARAMETER`` there proves a one-time
password beside the password, recorded on the token it creates the way a
second factor taken in the same sign-in is: what the ID token states of a
second factor proven at an earlier sign-in is decided on it.
"""

from __future__ import annotations

from xtr_clock import ClockInterface
from xtr_dependency_injection import Injected, as_service, when
from xtr_event_dispatcher import as_event_listener
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken

# The dispatcher reads the listener's annotation at runtime to find the event
# it hears, so the event class cannot hide under TYPE_CHECKING.
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)

from tests.support.sign_in_in_progress import SecondStepTrustResolver, SignInInProgressToken

from .config import ONE_TIME_PASSWORD_PARAMETER, PROMPT_ENV, SECOND_STEP_USER_IDENTIFIER

__all__ = [
    "hold_the_second_step",
    "prove_a_one_time_password_too",
    "second_step_trust_resolver",
]


@as_event_listener
@when(PROMPT_ENV)
async def hold_the_second_step(event: AuthenticationTokenCreatedEvent) -> None:
    """Leave ``carol``'s sign-in in progress once her password is proven."""
    created = event.get_authenticated_token()
    user = created.get_user()
    if (
        user is None
        or user.get_user_identifier() != SECOND_STEP_USER_IDENTIFIER
        or not isinstance(created, UsernamePasswordToken)
    ):
        return
    event.set_authenticated_token(
        SignInInProgressToken(user, created.get_firewall_name(), created.get_role_names()),
    )


@as_event_listener
@when(PROMPT_ENV)
async def prove_a_one_time_password_too(
    event: AuthenticationTokenCreatedEvent,
    clock: Injected[ClockInterface],
) -> None:
    """Record a one-time password proven now on the token of a login naming one."""
    request = event.get_request()
    if request is None or ONE_TIME_PASSWORD_PARAMETER not in request.get_query_params():
        return
    token = event.get_authenticated_token()
    token.set_authentication_proofs(
        {
            **token.get_authentication_proofs(),
            AuthenticationMethod.ONE_TIME_PASSWORD: int(clock.now().timestamp()),
        },
    )


@as_service
@when(PROMPT_ENV)
def second_step_trust_resolver(clock: ClockInterface) -> AuthenticationTrustResolver:
    """The deployment's trust resolver, which knows the second step, in place of the bundle's."""
    return SecondStepTrustResolver(clock=clock)
