"""End-to-end: with the workflow bundle active, templates ask the application's workflows."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle, bundle_active
from xtr_workflow.bundle import (
    TransitionConfig,
    WorkflowBundle,
    WorkflowConfig,
    WorkflowDefinitionConfig,
)
from xtr_workflow.exception import InvalidArgumentError

from xtr_jinja.bundle import JinjaBundle, JinjaConfig

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@final
class Post:
    marking: object = None


def _blog(config: WorkflowConfig) -> WorkflowConfig:
    return replace(
        config,
        workflows={
            "blog": WorkflowDefinitionConfig(
                supports=Post,
                places=("draft", "review", "published"),
                transitions={
                    "submit": TransitionConfig(froms="draft", tos="review"),
                    "publish": TransitionConfig(froms="review", tos="published"),
                },
            )
        },
    )


@as_bundle("bridge_workflow_settings")
class _Settings(Bundle):
    """Moves posts through a blog workflow, keeping nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        if bundle_active(builder, "workflow"):
            builder.prepend_extension_config(WorkflowConfig, _blog)
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


async def _render(source: str, *bundles: type[AnyBundle]) -> str:
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    kernel = Kernel("xtr_jinja", env="test", bundles=listed, resources=())
    async with await kernel.boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        return await environment.from_string(source).render_async(post=Post())


async def test_a_template_asks_the_workflow_of_its_subject() -> None:
    rendered = await _render(
        "{% if workflow_can(post, 'submit') %}submittable{% endif %}"
        " {{ workflow_marked_places(post)|join(',') }}"
        " {{ workflow_has_marked_place(post, 'published') }}",
        WorkflowBundle,
    )

    assert rendered == "submittable draft False"


async def test_an_unknown_workflow_name_is_the_workflow_error() -> None:
    with pytest.raises(InvalidArgumentError, match="Unable to find a workflow"):
        _ = await _render("{{ workflow_can(post, 'submit', 'moderation') }}", WorkflowBundle)


async def test_without_workflows_the_functions_are_absent() -> None:
    with pytest.raises(jinja2.UndefinedError, match="workflow_can"):
        _ = await _render("{{ workflow_can(post, 'submit') }}")
