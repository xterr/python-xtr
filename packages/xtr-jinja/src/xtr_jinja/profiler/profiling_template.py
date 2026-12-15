"""Templates whose rendering, and that of each of their blocks, is recorded."""

from __future__ import annotations

from contextlib import aclosing
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast, final, override

import jinja2

from xtr_jinja.exception import LogicError

from .profile import UNNAMED_TEMPLATE, ProfileKind
from .profile_recorder import ProfileRecorder
from .profiler_extension import PROFILE_RECORDER

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable, Iterator, MutableMapping

    from jinja2.runtime import Context

__all__ = ["ProfilingTemplate"]

type _Render = Callable[[Context], Iterator[str]]
"""What renders a template or a block, as the engine types it: by its synchronous rendering.

In an async environment it returns an async generator instead, which is the only kind
profiled here.
"""


@final
class ProfilingTemplate(jinja2.Template):
    """A template recording each time it renders, and each time one of its blocks does.

    The class an environment loads its templates as when it profiles them; the environment
    must be async and built with a :class:`~xtr_jinja.profiler.ProfilerExtension`, whose
    recorder every template records into.
    """

    @classmethod
    @override
    def _from_namespace(
        cls,
        environment: jinja2.Environment,
        namespace: MutableMapping[str, object],
        globals: MutableMapping[str, object],
    ) -> jinja2.Template:
        """Build the template from its compiled code, then record what it renders.

        Every way the engine loads a template ends here, a template read from the compiled
        cache included. Whoever renders the template or one of its blocks — the engine, a
        template extending or including it — calls the functions set here.

        Raises:
            LogicError: If the environment is synchronous, or has no recorder.
        """
        template = super()._from_namespace(environment, namespace, globals)
        recorder = _recorder_of(environment)
        name = template.name if template.name is not None else UNNAMED_TEMPLATE

        def recorded(render: _Render, kind: ProfileKind, rendered: str) -> _Render:
            return cast("_Render", _ProfiledRender(render, recorder, kind, name, rendered))

        template.root_render_func = recorded(template.root_render_func, "template", name)
        template.blocks = {
            block: recorded(render, "block", block) for block, render in template.blocks.items()
        }
        return template


@final
@dataclass(frozen=True, slots=True, eq=False)
class _ProfiledRender:
    """What renders a template or one of its blocks, recorded each time it runs."""

    _render: _Render
    _recorder: ProfileRecorder
    _kind: ProfileKind
    _template: str
    _name: str

    async def __call__(self, context: Context) -> AsyncGenerator[str]:
        """Render as the function wrapped does, piece by piece.

        The rendering is entered when its first piece is asked for and left when it stops,
        however it stops: at its end, on an error, cancelled, or closed by a reader that
        has read enough.
        """
        render = cast("Callable[[Context], AsyncGenerator[str]]", self._render)
        profile = self._recorder.enter(self._kind, self._template, self._name)
        try:
            async with aclosing(render(context)) as pieces:
                async for piece in pieces:
                    yield piece
        finally:
            self._recorder.leave(profile)

    @override
    def __eq__(self, other: object) -> bool:
        """Tell whether ``other`` is this rendering, or the function it wraps.

        A block rendering its parent's finds itself among the blocks of its name by the
        function the engine compiled for it, while the template holds this one in its place.
        """
        return other is self or other is self._render

    @override
    def __hash__(self) -> int:
        """Hash as the function wrapped does, which this one equals."""
        return hash(self._render)


def _recorder_of(environment: jinja2.Environment) -> ProfileRecorder:
    """Return the recorder ``environment`` was built with, refusing one that cannot profile."""
    if not environment.is_async:
        raise LogicError(
            "Templates are profiled as they render in an async environment: build it with "
            "enable_async=True."
        )
    recorder = cast("object", getattr(environment, PROFILE_RECORDER, None))
    if not isinstance(recorder, ProfileRecorder):
        raise LogicError(
            "A profiled template records into the recorder set on its environment: build "
            "it with a ProfilerExtension."
        )
    return recorder
