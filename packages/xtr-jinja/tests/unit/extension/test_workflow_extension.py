from __future__ import annotations

from typing import final

import jinja2
import pytest
from xtr_workflow import (
    DefinitionBuilder,
    Registry,
    StateMachine,
    Transition,
    TransitionBlocker,
)
from xtr_workflow.exception import InvalidArgumentError
from xtr_workflow.marking_store import MethodMarkingStore
from xtr_workflow.metadata import InMemoryMetadataStore
from xtr_workflow.support_strategy import InstanceOfSupportStrategy

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension.workflow_extension import WorkflowExtension

pytestmark = pytest.mark.anyio

_PUBLISH = Transition("publish", "review", "published")


@final
class _Post:
    def __init__(self, status: str | None = None) -> None:
        self.status = status


def _registry() -> Registry:
    definition = (
        DefinitionBuilder()
        .add_places(["draft", "review", "published"])
        .add_transitions([Transition("submit", "draft", "review"), _PUBLISH])
        .set_metadata_store(
            InMemoryMetadataStore(
                {"title": "Blog"},
                {"review": {"color": "orange"}},
                {_PUBLISH: {"label": "Go live"}},
            )
        )
        .build()
    )
    registry = Registry()
    registry.add_workflow(
        StateMachine(
            definition,
            MethodMarkingStore(single_state=True, marking_property="status"),
            name="blog",
        ),
        InstanceOfSupportStrategy(_Post),
    )
    return registry


def _extension() -> WorkflowExtension:
    return WorkflowExtension(_registry())


async def test_it_tells_whether_a_transition_is_enabled() -> None:
    extension = _extension()

    assert [await extension.can_transition(_Post(), name) for name in ("submit", "publish")] == [
        True,
        False,
    ]


async def test_it_lists_the_enabled_transitions() -> None:
    transitions = await _extension().get_enabled_transitions(_Post("review"))

    assert [transition.get_name() for transition in transitions] == ["publish"]


async def test_it_finds_an_enabled_transition_by_name() -> None:
    extension = _extension()

    assert await extension.get_enabled_transition(_Post("review"), "publish") is _PUBLISH
    assert await extension.get_enabled_transition(_Post("review"), "submit") is None


async def test_it_tells_whether_a_place_is_marked() -> None:
    extension = _extension()

    assert await extension.has_marked_place(_Post("review"), "review")
    assert not await extension.has_marked_place(_Post("review"), "draft")


async def test_it_lists_the_marked_places_by_name() -> None:
    assert await _extension().get_marked_places(_Post("review")) == ["review"]


async def test_it_lists_the_marked_places_with_their_tokens() -> None:
    marked = await _extension().get_marked_places(_Post("review"), places_name_only=False)

    assert marked == {"review": 1}


def test_it_reads_the_metadata_of_the_workflow_a_place_and_a_transition() -> None:
    extension = _extension()
    post = _Post()

    assert [
        extension.get_metadata(post, "title"),
        extension.get_metadata(post, "color", "review"),
        extension.get_metadata(post, "label", _PUBLISH),
    ] == ["Blog", "orange", "Go live"]


async def test_it_tells_why_a_transition_is_blocked() -> None:
    blockers = await _extension().build_transition_blocker_list(_Post(), "publish")

    assert [blocker.get_code() for blocker in blockers] == [TransitionBlocker.BLOCKED_BY_MARKING]


async def test_an_unknown_workflow_name_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="Unable to find a workflow"):
        _ = await _extension().can_transition(_Post(), "submit", "moderation")


def test_it_adds_the_workflow_functions() -> None:
    assert sorted(_extension().get_functions()) == [
        "workflow_can",
        "workflow_has_marked_place",
        "workflow_marked_places",
        "workflow_metadata",
        "workflow_transition",
        "workflow_transition_blockers",
        "workflow_transitions",
    ]


async def test_a_template_awaits_the_workflow() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [_extension()], {}
    )

    rendered = await environment.from_string(
        "{% if workflow_can(post, 'publish') %}publishable{% endif %}"
        "{% for transition in workflow_transitions(post) %} {{ transition.get_name() }}{% endfor %}"
        " {{ workflow_metadata(post, 'title') }}"
    ).render_async(post=_Post("review"))

    assert rendered == "publishable publish Blog"
