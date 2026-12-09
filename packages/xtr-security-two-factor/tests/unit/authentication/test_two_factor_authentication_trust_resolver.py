"""The trust resolver that knows a sign-in halfway through is not a finished one."""

from __future__ import annotations

from datetime import UTC, datetime

from xtr_clock import MockClock
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken

from tests.support.sign_in import a_first_factor_token, a_user
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)

_NOW = 1_700_000_000
_MINUTE = 60
_HOUR = 3600


def _core() -> AuthenticationTrustResolver:
    """Return the core resolver, its clock frozen: recent is two hours, very recent five minutes."""
    return AuthenticationTrustResolver(clock=MockClock(datetime.fromtimestamp(_NOW, tz=UTC)))


def _questions(resolver_class: type) -> set[str]:
    """Return the public methods ``resolver_class`` itself defines."""
    return {name for name in vars(resolver_class) if not name.startswith("_")}


def test_it_answers_every_question_itself() -> None:
    """It derives from the core resolver for the container's sake alone: no answer leaks through.

    A question the core resolver answers and this one does not would be
    answered by the core resolver this one was built as — its own clock and
    windows, blind to a pending sign-in — rather than by the one decorated.
    """
    contract = _questions(AuthenticationTrustResolverInterface)
    asked = contract | _questions(AuthenticationTrustResolver)

    assert asked <= _questions(TwoFactorAuthenticationTrustResolver)


def _resolver(
    *,
    recency_requires_second_factor: bool = False,
    second_factor_methods: tuple[str, ...] = ("otp",),
) -> TwoFactorAuthenticationTrustResolver:
    return TwoFactorAuthenticationTrustResolver(
        _core(),
        recency_requires_second_factor=recency_requires_second_factor,
        second_factor_methods=second_factor_methods,
    )


def _signed_in(**proven_ago: int) -> UsernamePasswordToken:
    """Return a signed-in token that proved each method the number of seconds ago given."""
    token = a_first_factor_token()
    token.set_authentication_proofs({method: _NOW - ago for method, ago in proven_ago.items()})
    return token


def _pending(**proven_ago: int) -> TwoFactorToken:
    """Return a pending sign-in whose first factor proved each method that long ago."""
    return TwoFactorToken(_signed_in(**proven_ago), "main", ["totp"], _NOW)


def test_the_core_resolver_alone_counts_a_pending_sign_in_fully_authenticated() -> None:
    """The reason the decoration exists: a pending token carries a user, and is not remembered."""
    assert _core().is_full_fledged(_pending(pwd=0))


def test_it_is_a_core_resolver_so_the_container_takes_it_for_the_one_it_decorates() -> None:
    assert issubclass(TwoFactorAuthenticationTrustResolver, AuthenticationTrustResolver)


def test_a_pending_sign_in_is_authenticated() -> None:
    assert _resolver().is_authenticated(_pending(pwd=0))


def test_a_pending_sign_in_is_not_remembered() -> None:
    assert not _resolver().is_remember_me(_pending(pwd=0))


def test_a_pending_sign_in_is_not_fully_authenticated() -> None:
    assert not _resolver().is_full_fledged(_pending(pwd=0))


def test_a_pending_sign_in_never_authenticated_recently() -> None:
    assert not _resolver().is_authenticated_recently(_pending(pwd=0))


def test_a_pending_sign_in_never_authenticated_very_recently() -> None:
    assert not _resolver().is_authenticated_very_recently(_pending(pwd=0))


def test_a_signed_in_token_is_authenticated_as_the_decorated_resolver_says() -> None:
    assert _resolver().is_authenticated(_signed_in(pwd=0))


def test_a_signed_in_token_is_fully_authenticated_as_the_decorated_resolver_says() -> None:
    assert _resolver().is_full_fledged(_signed_in(pwd=0))


def test_a_signed_in_token_is_recent_as_the_decorated_resolver_says() -> None:
    assert _resolver().is_authenticated_recently(_signed_in(pwd=_HOUR))


def test_a_signed_in_token_is_very_recent_as_the_decorated_resolver_says() -> None:
    assert _resolver().is_authenticated_very_recently(_signed_in(pwd=_MINUTE))


def test_a_stale_sign_in_is_not_recent_as_the_decorated_resolver_says() -> None:
    assert not _resolver().is_authenticated_recently(_signed_in(pwd=3 * _HOUR))


def test_a_remembered_sign_in_is_remembered_as_the_decorated_resolver_says() -> None:
    assert _resolver().is_remember_me(RememberMeToken(a_user(), "main"))


def test_no_token_is_not_authenticated() -> None:
    assert not _resolver().is_authenticated(None)


def test_by_default_a_password_entered_again_makes_a_sign_in_recent() -> None:
    assert _resolver().is_authenticated_recently(_signed_in(pwd=_MINUTE, otp=3 * _HOUR))


def test_a_password_entered_again_is_not_recent_when_the_second_factor_must_be() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert not resolver.is_authenticated_recently(_signed_in(pwd=_MINUTE, otp=3 * _HOUR))


def test_a_second_factor_proven_recently_is_recent_when_it_must_be() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert resolver.is_authenticated_recently(_signed_in(pwd=_MINUTE, otp=_HOUR))


def test_the_second_factor_must_be_very_recent_for_a_very_recent_sign_in() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert not resolver.is_authenticated_very_recently(_signed_in(pwd=_MINUTE, otp=10 * _MINUTE))


def test_a_sign_in_no_second_factor_stands_behind_is_recent_on_time_alone() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert resolver.is_authenticated_recently(_signed_in(pwd=_MINUTE))


def test_a_stale_sign_in_is_not_recent_though_its_second_factor_is_required() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert not resolver.is_authenticated_recently(_signed_in(pwd=3 * _HOUR, otp=3 * _HOUR))


def test_the_methods_a_second_factor_is_proven_by_are_the_ones_named() -> None:
    resolver = _resolver(recency_requires_second_factor=True, second_factor_methods=("hwk",))
    token = _signed_in(pwd=_MINUTE, otp=_MINUTE, hwk=3 * _HOUR)

    assert not resolver.is_authenticated_recently(token)


def _through_a_trusted_browser(**ago: int) -> UsernamePasswordToken:
    token = _signed_in(**ago)
    token.set_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE, value=True)
    return token


def test_a_sign_in_a_trusted_browser_let_past_its_step_is_not_recent_when_it_must_be() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert not resolver.is_authenticated_recently(_through_a_trusted_browser(pwd=_MINUTE))


def test_a_sign_in_a_trusted_browser_let_past_its_step_is_recent_once_its_factor_is() -> None:
    resolver = _resolver(recency_requires_second_factor=True)

    assert resolver.is_authenticated_recently(_through_a_trusted_browser(pwd=_MINUTE, otp=_MINUTE))


def test_by_default_a_sign_in_a_trusted_browser_let_past_its_step_is_recent_on_time() -> None:
    assert _resolver().is_authenticated_recently(_through_a_trusted_browser(pwd=_MINUTE))


def test_a_sign_in_stating_mfa_is_measured_by_its_mfa_proof() -> None:
    resolver = _resolver(recency_requires_second_factor=True, second_factor_methods=("mfa", "otp"))

    assert resolver.is_authenticated_recently(_signed_in(pop=_MINUTE, mfa=_MINUTE))
    assert not resolver.is_authenticated_recently(_signed_in(pwd=_MINUTE, mfa=3 * _HOUR))
