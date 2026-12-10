"""The configurator and the builder wiring code is run against without a kernel."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import bundle_active, named_factory
from xtr_security.bundle import SecurityConfig

from tests.support.wiring import RecordingBuilder, RecordingConfigurator
from xtr_security_webauthn.bundle import WebauthnConfig


def _built_from(text: str) -> int:
    return len(text)


_built_from.__annotations__ = {"text": str, "return": int}


def test_a_service_is_recorded_with_its_key_its_lifetime_its_tags_and_arguments() -> None:
    configurator = RecordingConfigurator()

    _ = (
        configurator.as_configurator()
        .set(named_factory(_built_from, "length"), qualifier="main", lifetime="scoped")
        .add_tag("a.tag", dispatcher="main")
        .set_argument("text", "abc")
    )

    definition = configurator.registered(int, "main")
    assert (definition.key, definition.lifetime) == ((int, "main"), "scoped")
    assert definition.tags == [("a.tag", {"dispatcher": "main"})]
    assert definition.arguments == {"text": "abc"}
    assert definition.parameters == {"text": str}


def test_an_instance_an_alias_and_a_scan_are_recorded() -> None:
    configurator = RecordingConfigurator()
    services = configurator.as_configurator()

    _ = services.instance("held", qualifier="main")
    services.alias(object, str, alias_qualifier="a", target_qualifier="main")
    services.load("a.module")

    assert configurator.instances == {(str, "main"): "held"}
    assert configurator.aliases == {(object, "a"): (str, "main")}
    assert configurator.loaded == ["a.module"]
    assert configurator.types() == [str]


def test_a_service_never_registered_is_not_found() -> None:
    configurator = RecordingConfigurator()

    with pytest.raises(LookupError, match="int"):
        _ = configurator.registered(int)


def test_the_builder_answers_its_bundles_configurations_services_and_parameters() -> None:
    webauthn = WebauthnConfig(rp_id="example.com")
    security = SecurityConfig()
    build = RecordingBuilder("orm", security=security, webauthn=webauthn, registered=(int,))
    builder = build.as_builder()

    builder.set_parameter("a.parameter", 1)

    assert bundle_active(builder, "orm")
    assert not bundle_active(builder, "cache")
    assert builder.get_extension_config(WebauthnConfig) is webauthn
    assert builder.get_extension_config(SecurityConfig) is security
    assert builder.has(int)
    assert not builder.has(str)
    assert build.parameters["a.parameter"] == 1
