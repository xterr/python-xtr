"""The services every firewall's second step shares, as the bundle registers them.

The fixture's application registers a condition of its own; its environments
name more of the application's own classes in the bundle's settings.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

import pytest
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_dependency_injection.exception import ServiceNotFoundError, ServiceResolutionError
from xtr_dependency_injection.testing import boot_for_test
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.authorization.access_decision_manager_interface import (
    AccessDecisionManagerInterface,
)
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)

from tests.fixtures.bundle_settings.config import (
    ALLOW_LIST_ENV,
    ALLOW_LIST_FROM_THE_ENVIRONMENT_ENV,
    ALLOW_LIST_VARIABLE,
    OWN_SERVICES_ENV,
    RUN_TOGETHER_ALLOW_LIST_ENV,
)
from tests.fixtures.bundle_settings.services import (
    MARKED,
    LastProviderFirst,
    MarkedTokenFactory,
    OfficeNetworks,
    SkipsHenry,
)
from tests.support.sign_in import a_context, a_first_factor_token, a_passport, a_request, a_user
from xtr_security_two_factor import (
    AuthenticationContextFactory,
    AuthenticationContextFactoryInterface,
    DefaultIpWhitelistProvider,
    IpWhitelistProviderInterface,
    SecretEncrypterInterface,
    TwoFactorAuthenticationTrustResolver,
    TwoFactorConditionRegistry,
    TwoFactorInProgressVoter,
    TwoFactorProviderDecider,
    TwoFactorProviderDeciderInterface,
    TwoFactorProviderInitiator,
    TwoFactorToken,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_dependency_injection import BootedKernel
    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from xtr_security_two_factor import AuthenticationContext

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.bundle_settings"

#: Where the frozen clock stands.
_NOW: Final = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)

#: How long ago a proof is that no recency window reaches.
_LONG_AGO: Final = 3 * 3600


def _kernel(env: str = "test") -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(_FIXTURE, env=env, debug=True, bundles={TwoFactorBundle: {"all": True}})


async def _frozen(env: str = "test") -> BootedKernel:
    """Boot the fixture's application in ``env``, its clock frozen at :data:`_NOW`."""
    return await boot_for_test(_kernel(env), env=env, overrides={Clock: Clock(MockClock(_NOW))})


async def _resolved[T](service: type[T], env: str = "test") -> T:
    """Return ``service`` as the fixture's application, built in ``env``, builds it."""
    async with await _kernel(env).boot() as booted:
        return await booted.container.get(service)


def _first_factor(
    identifier: str = "ada",
    *,
    address: str | None = None,
    methods: tuple[str, ...] = (AuthenticationMethod.PASSWORD,),
    token_class: type[UsernamePasswordToken | PostAuthenticationToken] = UsernamePasswordToken,
) -> AuthenticationContext:
    """Return the context of a first factor proving ``identifier``, as the arguments describe."""
    user = a_user(identifier)
    token: TokenInterface = token_class(user, "main", user.get_roles())
    return a_context(
        token,
        request=a_request("/login", address),
        passport=a_passport(user, methods),
    )


async def _starts_a_second_step(context: AuthenticationContext, env: str = "test") -> bool:
    """Tell whether the conditions of the application built in ``env`` start a step."""
    async with await _kernel(env).boot() as booted:
        registry = await booted.container.get(TwoFactorConditionRegistry)
        return await registry.should_perform_two_factor_authentication(context)


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["sms"], 0)


async def test_a_first_factor_of_a_listed_kind_starts_a_second_step() -> None:
    assert await _starts_a_second_step(_first_factor())


async def test_the_condition_the_application_registered_is_asked() -> None:
    assert not await _starts_a_second_step(_first_factor("henry"))


async def test_the_condition_the_settings_name_is_asked() -> None:
    assert not await _starts_a_second_step(_first_factor("grace"), OWN_SERVICES_ENV)


async def test_the_built_in_conditions_are_asked_before_the_applications() -> None:
    async with await _kernel().boot() as booted:
        registry = await booted.container.get(TwoFactorConditionRegistry)
        started = await registry.should_perform_two_factor_authentication(
            _first_factor("henry", methods=(AuthenticationMethod.MULTIPLE_FACTORS,)),
        )
        condition = await booted.container.get(SkipsHenry)

    assert not started
    assert condition.asked == []


async def test_a_first_factor_of_a_kind_the_settings_leave_out_starts_no_step() -> None:
    context = _first_factor(token_class=PostAuthenticationToken)

    assert not await _starts_a_second_step(context, ALLOW_LIST_ENV)


async def test_a_sign_in_from_the_configured_allow_list_starts_no_step() -> None:
    assert not await _starts_a_second_step(_first_factor(address="10.1.2.3"), ALLOW_LIST_ENV)


async def test_a_sign_in_from_off_the_allow_list_starts_a_step() -> None:
    assert await _starts_a_second_step(_first_factor(address="198.51.100.7"), ALLOW_LIST_ENV)


async def test_the_applications_own_allow_list_is_read() -> None:
    context = _first_factor(address="192.0.2.10")

    assert not await _starts_a_second_step(context, OWN_SERVICES_ENV)


async def test_networks_run_together_in_one_entry_stop_the_build_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"10\.0\.0\.0/8, 192\.168\.0\.0/16"'):
        _ = await _kernel(RUN_TOGETHER_ALLOW_LIST_ENV).boot()


def _reading_the_allow_list_from(value: str) -> Kernel:
    return Kernel(
        _FIXTURE,
        env=ALLOW_LIST_FROM_THE_ENVIRONMENT_ENV,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
        environ={ALLOW_LIST_VARIABLE: value},
    )


async def test_an_entry_read_from_the_environment_is_checked_once_it_is_read() -> None:
    async with await _reading_the_allow_list_from("10.0.0.0/33").boot() as booted:
        with pytest.raises(ServiceResolutionError, match=r'"10\.0\.0\.0/33"') as refused:
            _ = await booted.container.get(IpWhitelistProviderInterface)

    assert isinstance(refused.value.__cause__, InvalidConfigurationError)


async def test_an_entry_read_from_the_environment_that_names_a_network_is_kept() -> None:
    async with await _reading_the_allow_list_from("10.0.0.0/8").boot() as booted:
        provider = await booted.container.get(IpWhitelistProviderInterface)

        assert await provider.get_whitelisted_ips(_first_factor()) == ("10.0.0.0/8",)


@pytest.mark.parametrize(
    ("service", "shipped"),
    [
        (TwoFactorProviderDeciderInterface, TwoFactorProviderDecider),
        (TwoFactorTokenFactoryInterface, TwoFactorTokenFactory),
        (IpWhitelistProviderInterface, DefaultIpWhitelistProvider),
        (AuthenticationContextFactoryInterface, AuthenticationContextFactory),
    ],
)
async def test_a_setting_left_unset_registers_the_shipped_class(
    service: type[object],
    shipped: type[object],
) -> None:
    assert type(await _resolved(service)) is shipped


@pytest.mark.parametrize(
    ("service", "own"),
    [
        (TwoFactorProviderDeciderInterface, LastProviderFirst),
        (TwoFactorTokenFactoryInterface, MarkedTokenFactory),
        (IpWhitelistProviderInterface, OfficeNetworks),
    ],
)
async def test_a_class_the_settings_name_is_built_by_the_container(
    service: type[object],
    own: type[object],
) -> None:
    assert type(await _resolved(service, OWN_SERVICES_ENV)) is own


async def test_the_initiator_holds_a_first_factor_back_with_the_applications_own_services() -> None:
    async with await _kernel(OWN_SERVICES_ENV).boot() as booted:
        initiator = await booted.container.get(TwoFactorProviderInitiator)
        pending = await initiator.begin_two_factor_authentication(_first_factor())

    assert pending is not None
    assert pending.get_current_two_factor_provider() == "mail"
    assert pending.get_attribute(MARKED) is True


async def test_a_pending_sign_in_starts_on_the_applications_clock() -> None:
    async with await _frozen() as booted:
        factory = await booted.container.get(TwoFactorTokenFactoryInterface)
        pending = factory.create(a_first_factor_token(), "main", ["sms"])

    assert pending.get_started_at() == int(_NOW.timestamp())


async def test_the_voter_grants_a_pending_sign_in_the_steps_own_paths() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        manager = await unit.get(AccessDecisionManagerInterface)
        pending = await manager.decide(_pending(), ["IS_AUTHENTICATED_2FA_IN_PROGRESS"])
        finished = await manager.decide(
            a_first_factor_token(),
            ["IS_AUTHENTICATED_2FA_IN_PROGRESS"],
        )

    assert pending
    assert not finished


async def test_the_voter_is_registered_once() -> None:
    voter = await _resolved(TwoFactorInProgressVoter)

    assert isinstance(voter, TwoFactorInProgressVoter)


async def test_the_trust_resolver_every_reader_asks_for_is_the_decorated_one() -> None:
    resolver = await _resolved(AuthenticationTrustResolverInterface)

    assert isinstance(resolver, TwoFactorAuthenticationTrustResolver)
    assert resolver.is_authenticated(_pending())
    assert not resolver.is_full_fledged(_pending())


def _proven(seconds_since_the_second_factor: int) -> TokenInterface:
    """Return a sign-in whose password was proven now, its code ``seconds_since...`` ago."""
    token = a_first_factor_token()
    now = int(_NOW.timestamp())
    token.set_authentication_proofs(
        {
            AuthenticationMethod.PASSWORD: now,
            AuthenticationMethod.ONE_TIME_PASSWORD: now - seconds_since_the_second_factor,
        },
    )
    return token


async def test_a_password_proven_again_keeps_a_sign_in_recent_by_default() -> None:
    async with await _frozen() as booted:
        resolver = await booted.container.get(AuthenticationTrustResolverInterface)

        assert resolver.is_authenticated_recently(_proven(_LONG_AGO))


async def test_recency_is_the_second_factors_when_the_settings_say_so() -> None:
    async with await _frozen(OWN_SERVICES_ENV) as booted:
        resolver = await booted.container.get(AuthenticationTrustResolverInterface)

        assert not resolver.is_authenticated_recently(_proven(_LONG_AGO))
        assert resolver.is_authenticated_recently(_proven(60))


async def test_an_application_offering_no_authenticator_app_has_no_encrypter() -> None:
    async with await _kernel().boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(SecretEncrypterInterface)
