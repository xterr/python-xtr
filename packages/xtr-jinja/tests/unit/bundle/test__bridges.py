from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_stopwatch import Stopwatch
from xtr_translation.bundle import EXTRACTOR_TAG

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import EXTENSION_TAG, JinjaConfig, _bridges
from xtr_jinja.bundle._bridges import process_bridges, register_bridges
from xtr_jinja.extension.asset_extension import AssetExtension
from xtr_jinja.extension.csp_extension import CspExtension
from xtr_jinja.extension.csrf_extension import CsrfExtension
from xtr_jinja.extension.security_extension import SecurityExtension
from xtr_jinja.extension.serializer_extension import SerializerExtension
from xtr_jinja.extension.stopwatch_extension import StopwatchExtension
from xtr_jinja.extension.translation_extension import TranslationExtension
from xtr_jinja.extension.workflow_extension import WorkflowExtension
from xtr_jinja.translation import TemplateExtractor

if TYPE_CHECKING:
    import pytest
    from xtr_dependency_injection import Definition
    from xtr_dependency_injection.builder.service_configurator import BuildState


def _registered(*active: str, config: JinjaConfig | None = None) -> BuildState:
    """Register the bridges into a build whose active bundles are ``active``."""
    state = build_state()
    builder = builder_of(state)
    builder.set_parameter("kernel.bundles", dict.fromkeys(active, "bundle"))
    register_bridges(config or JinjaConfig(), services_of(state), builder)
    return state


def test_without_a_bridged_bundle_nothing_is_registered() -> None:
    state = _registered()

    assert builder_of(state).get_definitions() == ()


def test_with_translation_the_extension_reaches_the_environment() -> None:
    state = _registered("translation")

    assert definition_of(state, TranslationExtension).get_tag(EXTENSION_TAG) == [{}]


def test_with_translation_the_extractor_reads_the_configured_templates() -> None:
    state = _registered("translation", config=JinjaConfig(file_name_pattern=("*.tpl",)))

    extractor = definition_of(state, TemplateExtractor)
    assert extractor.get_tag(EXTRACTOR_TAG) == [{"alias": "jinja"}]
    assert extractor.arguments["name_patterns"] == ["*.tpl"]


def test_with_the_serializer_its_extension_reaches_the_environment() -> None:
    state = _registered("serializer")

    assert definition_of(state, SerializerExtension).get_tag(EXTENSION_TAG) == [{}]


def test_with_workflows_their_extension_reaches_the_environment() -> None:
    state = _registered("workflow")

    assert definition_of(state, WorkflowExtension).get_tag(EXTENSION_TAG) == [{}]


def test_with_security_its_extension_reaches_the_environment() -> None:
    state = _registered("security")

    assert definition_of(state, SecurityExtension).get_tag(EXTENSION_TAG) == [{}]


def test_with_assets_their_extension_reaches_the_environment_adding_no_nonce() -> None:
    extension = definition_of(_registered("asset"), AssetExtension)

    assert extension.get_tag(EXTENSION_TAG) == [{}]
    assert extension.arguments["adds_nonce"] is False


def test_with_assets_and_a_policy_the_asset_tags_carry_the_nonce() -> None:
    extension = definition_of(_registered("asset", "csp"), AssetExtension)

    assert extension.arguments["adds_nonce"] is True


def test_with_a_policy_its_extension_reaches_the_environment() -> None:
    state = _registered("csp")

    assert definition_of(state, CspExtension).get_tag(EXTENSION_TAG) == [{}]
    assert not builder_of(state).has(AssetExtension)


@final
class _Manager:
    pass


def _processed(*, manager: bool) -> BuildState:
    """Process the bridges in a build holding a forgery token manager when ``manager``."""
    state = build_state()
    if manager:
        services = services_of(state)
        _ = services.set(_Manager)
        services.alias(CsrfTokenManagerInterface, _Manager)
    process_bridges(builder_of(state))
    return state


def test_with_a_token_manager_the_csrf_extension_reaches_the_environment() -> None:
    state = _processed(manager=True)

    assert definition_of(state, CsrfExtension).get_tag(EXTENSION_TAG) == [{}]


def test_without_a_token_manager_no_csrf_extension_is_registered() -> None:
    state = _processed(manager=False)

    assert not builder_of(state).has(CsrfExtension)


def test_without_the_csrf_package_no_csrf_extension_is_registered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def nowhere(name: str) -> None:
        del name

    monkeypatch.setattr(_bridges, "find_spec", nowhere)

    state = _processed(manager=True)

    assert not builder_of(state).has(CsrfExtension)


def _timed(*, stopwatch: bool) -> Definition:
    """Process the bridges in a build holding a stopwatch when ``stopwatch``."""
    state = build_state()
    if stopwatch:
        _ = services_of(state).set(Stopwatch)
    process_bridges(builder_of(state))
    return definition_of(state, StopwatchExtension)


def test_the_stopwatch_extension_reaches_the_environment_enabled_in_debug_mode() -> None:
    extension = _timed(stopwatch=True)

    assert extension.get_tag(EXTENSION_TAG) == [{}]
    assert extension.arguments["enabled"] == "%kernel.debug%"


def test_with_a_stopwatch_the_extension_is_handed_it() -> None:
    assert _timed(stopwatch=True).provider.__annotations__["stopwatch"] is Stopwatch


def test_without_a_stopwatch_the_extension_is_handed_none() -> None:
    assert "stopwatch" not in _timed(stopwatch=False).provider.__annotations__


def test_without_the_stopwatch_package_no_stopwatch_extension_is_registered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def nowhere(name: str) -> None:
        del name

    monkeypatch.setattr(_bridges, "find_spec", nowhere)
    state = build_state()

    process_bridges(builder_of(state))

    assert not builder_of(state).has(StopwatchExtension)
