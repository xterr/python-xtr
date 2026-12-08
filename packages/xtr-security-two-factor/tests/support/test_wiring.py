"""The configurator and the builder wiring code is exercised with, without a kernel."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import bundle_active
from xtr_security.bundle import FirewallConfig, SecurityConfig

from tests.support.wiring import (
    NO_PEERS,
    KeyedServiceLocator,
    OneServiceLocator,
    RecordingConfigurator,
    an_empty_locator,
    with_peers,
    with_security,
)


class _Service:
    """A service registered by its class."""


def _service() -> _Service:
    return _Service()


_service.__annotations__ = {"return": _Service}


def test_a_class_is_registered_as_itself() -> None:
    configurator = RecordingConfigurator()

    definition = configurator.set(_Service, qualifier="main")

    assert definition.key == (_Service, "main")


def test_a_factory_is_registered_as_what_it_returns() -> None:
    configurator = RecordingConfigurator()

    definition = configurator.set(_service)

    assert definition.key == (_Service, None)


def test_a_service_is_a_singleton_unless_told_otherwise() -> None:
    configurator = RecordingConfigurator()

    assert configurator.set(_Service).lifetime == "singleton"
    assert configurator.set(_service, lifetime="scoped").lifetime == "scoped"


def test_the_tags_given_are_kept() -> None:
    definition = RecordingConfigurator().set(_Service).add_tag("listener", dispatcher="main")

    assert definition.tags == [("listener", {"dispatcher": "main"})]


def test_the_arguments_given_are_kept() -> None:
    definition = RecordingConfigurator().set(_Service).set_argument("names", ())

    assert definition.arguments == {"names": ()}


def test_the_service_decorated_is_kept() -> None:
    definition = RecordingConfigurator().set(_service).set_decorated_service(_Service)

    assert definition.decorates is _Service


def test_a_registered_service_is_found_by_its_key() -> None:
    configurator = RecordingConfigurator()
    definition = configurator.set(_Service, qualifier="main")

    assert configurator.registered(_Service, "main") is definition


def test_a_service_never_registered_is_not_found() -> None:
    with pytest.raises(LookupError, match="_Service"):
        _ = RecordingConfigurator().registered(_Service, "main")


def test_an_alias_is_kept_with_the_service_it_reaches() -> None:
    configurator = RecordingConfigurator()

    configurator.alias(object, _Service, alias_qualifier="step", target_qualifier="main")

    assert configurator.aliases == {(object, "step"): (_Service, "main")}


def test_the_modules_asked_to_be_scanned_are_kept_in_order() -> None:
    configurator = RecordingConfigurator()

    configurator.load("first")
    configurator.load("second")

    assert configurator.loaded == ["first", "second"]


def test_a_builder_with_peers_reports_them_active() -> None:
    builder = with_peers("translation")

    assert bundle_active(builder, "translation")
    assert not bundle_active(builder, "lock")


def test_a_builder_with_no_peers_reports_none_active() -> None:
    assert not bundle_active(NO_PEERS, "translation")


def test_a_parameter_set_is_answered() -> None:
    builder = with_peers()
    flag: object = True

    builder.set_parameter("two_factor.flag", flag)

    assert builder.has_parameter("two_factor.flag")
    assert builder.get_parameter("two_factor.flag") is flag


def test_a_parameter_never_set_is_not_there() -> None:
    assert not with_peers("orm").has_parameter("two_factor.flag")


def test_a_builder_answers_the_security_configuration_it_was_given() -> None:
    security = SecurityConfig(firewalls={"main": FirewallConfig(security=False)})

    assert with_security(security).get_extension_config(SecurityConfig) is security


def test_a_builder_knows_no_other_configuration() -> None:
    with pytest.raises(LookupError, match="security"):
        _ = with_peers().get_extension_config("translation")


@pytest.mark.anyio
async def test_a_locator_hands_out_its_service_under_no_key() -> None:
    service = _Service()
    locator = OneServiceLocator(service)

    assert await locator.as_locator().get(None) is service
    assert locator.asked == 1


@pytest.mark.anyio
async def test_a_locator_holds_nothing_under_a_key() -> None:
    locator = OneServiceLocator(_Service())

    with pytest.raises(LookupError, match="'main'"):
        _ = await locator.get("main")


def test_a_locator_nobody_asked_counts_nothing() -> None:
    assert OneServiceLocator(_Service()).asked == 0


def test_an_instance_registered_is_kept_under_its_type_and_qualifier() -> None:
    configurator = RecordingConfigurator()
    service = _Service()

    _ = configurator.instance(service, qualifier="main")

    assert configurator.instances[(_Service, "main")] is service
    assert configurator.registered(_Service, "main").lifetime == "singleton"


def test_a_locator_holds_its_service_under_no_key_alone() -> None:
    locator = OneServiceLocator(_Service())

    assert None in locator
    assert "main" not in locator


@pytest.mark.anyio
async def test_an_empty_locator_holds_nothing() -> None:
    locator = an_empty_locator(_Service)

    assert None not in locator
    with pytest.raises(LookupError, match="None"):
        _ = await locator.get(None)


@pytest.mark.anyio
async def test_a_keyed_locator_hands_out_each_service_under_its_key() -> None:
    first, second = _Service(), _Service()
    locator = KeyedServiceLocator({"first": first, "second": second}).as_locator()

    assert await locator.get("first") is first
    assert await locator.get("second") is second


@pytest.mark.anyio
async def test_a_keyed_locator_holds_nothing_under_another_key() -> None:
    locator = KeyedServiceLocator({"first": _Service()})

    assert "first" in locator
    assert "other" not in locator
    with pytest.raises(LookupError, match="'other'"):
        _ = await locator.get("other")
