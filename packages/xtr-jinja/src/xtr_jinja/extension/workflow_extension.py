"""The ``workflow_*`` functions, over the application's workflows."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_workflow import Registry  # noqa: TC002 — read when the container evaluates the annotations

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_workflow import Transition, TransitionBlockerList

__all__ = ["WorkflowExtension"]


@final
class WorkflowExtension(AbstractExtension):
    """Asks the workflow moving a subject what it may do next, from templates.

    Each function finds the workflow through the registry, by its subject — and by ``name``
    when several workflows move it::

        {% if workflow_can(post, 'publish') %}...{% endif %}
        {% for transition in workflow_transitions(post) %}{{ transition.get_name() }}{% endfor %}

    What reads a marking or checks a transition may ask the workflow's listeners, so it is
    awaited, as a template rendered by an async environment does for itself.

    Raises:
        InvalidArgumentError: From every function, when no workflow moves the subject, or
            several do and no ``name`` picks one.
    """

    __slots__ = ("_registry",)

    def __init__(self, registry: Registry) -> None:
        """Find each subject's workflow in ``registry``."""
        self._registry = registry

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {
            "workflow_can": self.can_transition,
            "workflow_transitions": self.get_enabled_transitions,
            "workflow_transition": self.get_enabled_transition,
            "workflow_has_marked_place": self.has_marked_place,
            "workflow_marked_places": self.get_marked_places,
            "workflow_metadata": self.get_metadata,
            "workflow_transition_blockers": self.build_transition_blocker_list,
        }

    async def can_transition(
        self, subject: object, transition_name: str, name: str | None = None
    ) -> bool:
        """Tell whether the transition ``transition_name`` is enabled for ``subject``."""
        return await self._registry.get(subject, name).can(subject, transition_name)

    async def get_enabled_transitions(
        self, subject: object, name: str | None = None
    ) -> list[Transition]:
        """Return every transition enabled for ``subject``."""
        return await self._registry.get(subject, name).get_enabled_transitions(subject)

    async def get_enabled_transition(
        self, subject: object, transition: str, name: str | None = None
    ) -> Transition | None:
        """Return the first transition named ``transition`` enabled for ``subject``, if any."""
        return await self._registry.get(subject, name).get_enabled_transition(subject, transition)

    async def has_marked_place(
        self, subject: object, place_name: str, name: str | None = None
    ) -> bool:
        """Tell whether ``subject`` is in the place ``place_name``."""
        marking = await self._registry.get(subject, name).get_marking(subject)
        return marking.has(place_name)

    async def get_marked_places(
        self, subject: object, places_name_only: bool = True, name: str | None = None
    ) -> list[str] | dict[str, int]:
        """Return the places ``subject`` is in: their names, or each with its token count."""
        places = (await self._registry.get(subject, name).get_marking(subject)).get_places()
        return list(places) if places_name_only else places

    def get_metadata(
        self,
        subject: object,
        key: str,
        metadata_subject: str | Transition | None = None,
        name: str | None = None,
    ) -> object | None:
        """Return the metadata ``key`` of the workflow, of a place or of a transition.

        Args:
            subject: The object the workflow moves.
            key: The metadata entry to read.
            metadata_subject: A place's name, a transition, or ``None`` for the workflow.
            name: The workflow's name, when several move ``subject``.
        """
        store = self._registry.get(subject, name).get_metadata_store()
        return store.get_metadata(key, metadata_subject)

    async def build_transition_blocker_list(
        self, subject: object, transition_name: str, name: str | None = None
    ) -> TransitionBlockerList:
        """Return why the transition ``transition_name`` is blocked for ``subject``."""
        workflow = self._registry.get(subject, name)
        return await workflow.build_transition_blocker_list(subject, transition_name)
