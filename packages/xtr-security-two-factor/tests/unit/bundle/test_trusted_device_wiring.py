"""Registering trusted browsers, when the deployment lets users trust one."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest
from starlette.datastructures import MutableHeaders
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel, ServiceLocator
from xtr_dependency_injection.exception import ServiceNotFoundError, ServiceResolutionError
from xtr_dependency_injection.testing import boot_for_test
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_http_kernel.event.response_event import ResponseEvent

from tests.fixtures.bundle_settings.config import (
    TRUSTED_DEVICE_ENV,
    TRUSTED_DEVICE_SECRET_VARIABLE,
    UNKEYED_TRUSTED_DEVICE_ENV,
)
from tests.support.sign_in import a_context, a_request, a_user
from tests.support.trusted_devices import Browser
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor import (
    EmailCredentialRepositoryInterface,
    TrustedDeviceManager,
    TrustedDeviceManagerInterface,
    TrustedDeviceRepositoryInterface,
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._trusted_device_wiring import register_trusted_devices
from xtr_security_two_factor.bundle.email_config import EmailConfig
from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device._trust_token import parse_cookie_value
from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie
from xtr_security_two_factor.trusted_device.trusted_device_cookie_listener import (
    TrustedDeviceCookieListener,
)

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.bundle_settings"

#: The secret the environment holds.
_ENVIRON: Final = {TRUSTED_DEVICE_SECRET_VARIABLE: "a-secret-from-the-environment-of-32-bytes"}

#: Where the frozen clock stands.
_NOW: Final = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)


def _kernel(env: str = "test") -> Kernel:
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
        environ=_ENVIRON,
    )


def test_switched_off_nothing_is_registered() -> None:
    services = RecordingConfigurator()

    register_trusted_devices(services.as_configurator(), TwoFactorConfig())

    assert services.definitions == []
    assert services.aliases == {}


def test_the_generation_weighs_only_the_factors_offered() -> None:
    services = RecordingConfigurator()
    config = TwoFactorConfig(trusted_device=TrustedDeviceConfig(enabled=True))

    register_trusted_devices(services.as_configurator(), config)
    factory = services.registered(TrustedDeviceManager, None).provider

    assert "totp_credential_repository" not in factory.__annotations__
    assert "backup_code_repository" not in factory.__annotations__
    assert "email_credential_repository" not in factory.__annotations__


def test_the_generation_weighs_the_address_when_codes_are_sent_by_email() -> None:
    services = RecordingConfigurator()
    config = TwoFactorConfig(
        trusted_device=TrustedDeviceConfig(enabled=True),
        email=EmailConfig(enabled=True),
    )

    register_trusted_devices(services.as_configurator(), config)
    factory = services.registered(TrustedDeviceManager, None).provider

    assert factory.__annotations__["email_credential_repository"] is (
        EmailCredentialRepositoryInterface
    )


def test_the_cookie_listener_is_one_for_the_application_on_the_main_dispatcher() -> None:
    services = RecordingConfigurator()

    register_trusted_devices(
        services.as_configurator(),
        TwoFactorConfig(trusted_device=TrustedDeviceConfig(enabled=True)),
    )

    listener = services.registered(TrustedDeviceCookieListener, None)
    assert listener.tags == [("event_dispatcher.subscriber", {})]


async def test_switched_off_there_is_no_manager_and_no_store() -> None:
    async with await _kernel().boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(TrustedDeviceManagerInterface)
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(TrustedDeviceRepositoryInterface)


async def test_switched_on_the_manager_is_the_shipped_one() -> None:
    async with await _kernel(TRUSTED_DEVICE_ENV).boot() as booted:
        manager = await booted.container.get(TrustedDeviceManagerInterface)

    assert type(manager) is TrustedDeviceManager


async def test_a_browser_is_trusted_on_the_applications_clock_for_the_configured_lifetime() -> None:
    async with await boot_for_test(
        _kernel(TRUSTED_DEVICE_ENV),
        env=TRUSTED_DEVICE_ENV,
        overrides={Clock: Clock(MockClock(_NOW))},
    ) as booted:
        manager = await booted.container.get(TrustedDeviceManagerInterface)
        repository = await booted.container.get(TrustedDeviceRepositoryInterface)
        browser = Browser()
        await manager.add_trusted_device(a_user(), browser.request(), "main")
        handed = browser.take()
        assert handed is not None
        parsed = parse_cookie_value(handed.value)
        assert parsed is not None
        device = await repository.find(parsed[0])

    assert device is not None
    assert device.get_created_at() == _NOW
    assert (device.get_expires_at() - _NOW).total_seconds() == 3600


async def test_a_browser_trusted_skips_the_step_through_the_registrys_conditions() -> None:
    async with await _kernel(TRUSTED_DEVICE_ENV).boot() as booted:
        manager = await booted.container.get(TrustedDeviceManagerInterface)
        registry = await booted.container.get(TwoFactorConditionRegistry)
        browser = Browser()
        await manager.add_trusted_device(a_user(), browser.request(), "main")
        _ = browser.take()

        started = await registry.should_perform_two_factor_authentication(
            a_context(request=browser.request()),
        )

    assert not started


async def test_with_no_secret_the_application_boots_and_the_manager_names_the_setting() -> None:
    async with await _kernel(UNKEYED_TRUSTED_DEVICE_ENV).boot() as booted:
        with pytest.raises(ServiceResolutionError) as reported:
            _ = await booted.container.get(TrustedDeviceManagerInterface)

    cause = reported.value.__cause__
    assert isinstance(cause, InvalidConfigurationError)
    assert '"trusted_device.secret"' in str(cause)


async def test_with_no_secret_the_conditions_are_built_and_name_it_weighing_a_browser() -> None:
    async with await _kernel(UNKEYED_TRUSTED_DEVICE_ENV).boot() as booted:
        registry = await booted.container.get(TwoFactorConditionRegistry)
        with pytest.raises(ServiceResolutionError) as reported:
            _ = await registry.should_perform_two_factor_authentication(a_context())

    assert '"trusted_device.secret"' in str(reported.value.__cause__)


async def test_the_manager_is_reached_on_first_use_through_its_locator() -> None:
    async with await _kernel(TRUSTED_DEVICE_ENV).boot() as booted:
        managers = await booted.container.get(ServiceLocator[TrustedDeviceManagerInterface])
        manager = trusted_device_manager_on_first_use(managers)
        browser = Browser()
        await manager.add_trusted_device(a_user(), browser.request(), "main")
        _ = browser.take()
        registered = await booted.container.get(TrustedDeviceManagerInterface)
        trusted = await registered.is_trusted_device(a_user(), browser.request(), "main")

    assert trusted


async def test_the_staged_cookie_is_written_through_the_main_dispatcher() -> None:
    cookie = TrustedDeviceCookie("__Host-two_factor_trusted", "value")
    bag: dict[str, object] = {"_xtr_two_factor_trusted_device_cookie": cookie}
    event = ResponseEvent(a_request(), bag, 302, MutableHeaders())
    async with await _kernel(TRUSTED_DEVICE_ENV).boot() as booted:
        dispatcher = await booted.container.get(EventDispatcherInterface)
        _ = await dispatcher.dispatch(event)

    assert cookie.header_value() in event.headers.getlist("set-cookie")
