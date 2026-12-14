from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation.bundle import EXTRACTOR_TAG

from tests.support.builds import build_state, builder_of, definition_of, services_of
from xtr_jinja.bundle import EXTENSION_TAG, JinjaConfig
from xtr_jinja.bundle._bridges import register_bridges
from xtr_jinja.extension.serializer_extension import SerializerExtension
from xtr_jinja.extension.translation_extension import TranslationExtension
from xtr_jinja.extension.workflow_extension import WorkflowExtension
from xtr_jinja.translation import TemplateExtractor

if TYPE_CHECKING:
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
