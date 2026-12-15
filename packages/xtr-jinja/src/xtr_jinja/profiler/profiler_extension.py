"""What a profiled environment needs on it: its recorder, and the hook timing each macro."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final, override

import jinja2
from jinja2.runtime import Macro

from xtr_jinja.extension import AbstractExtension

from .profile_recorder import ProfileRecorder

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping

__all__ = ["PROFILE_MACRO", "PROFILE_RECORDER", "ProfilerExtension"]

PROFILE_MACRO: Final = "xtr_profile_macro"
"""The environment attribute a profiled template's code hands each macro it defines to."""

PROFILE_RECORDER: Final = "xtr_profile_recorder"
"""The environment attribute a profiled template reads its recorder from."""


@final
class ProfilerExtension(AbstractExtension):
    """Sets on the environment what its profiled templates record through.

    A profiled environment is built from three parts that only work together:
    :class:`~xtr_jinja.profiler.ProfilingTemplate` times each template and block,
    :class:`~xtr_jinja.profiler.ProfilingCodeGenerator` compiles each macro to be timed, and
    this extension hands both the recorder they record into.
    """

    __slots__ = ("_recorder",)

    def __init__(self, recorder: ProfileRecorder) -> None:
        """Record into ``recorder``."""
        self._recorder = recorder

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        """Return the recorder, and the hook compiled templates wrap their macros with."""
        return {PROFILE_MACRO: self.profile_macro, PROFILE_RECORDER: self._recorder}

    def profile_macro(self, macro: Macro, template: str, name: str) -> _ProfiledMacro:
        """Return ``macro`` recorded each time it is called, and otherwise unchanged.

        Args:
            macro: The macro a template just defined.
            template: The template defining it.
            name: The name it is defined under.
        """
        return _ProfiledMacro(macro, self._recorder, template, name)


@final
@dataclass(frozen=True, slots=True, eq=False, repr=False)
class _ProfiledMacro:
    """A macro recorded each time it is called.

    A template sees the macro it defined: called the same way, with the same attributes,
    printed the same.
    """

    _macro: Macro
    _recorder: ProfileRecorder
    _template: str
    _name: str

    # Marked as the macro's own call is, so the engine hands this one the evaluation
    # context too — it goes on to the macro, which escapes by it.
    @jinja2.pass_eval_context
    async def __call__(self, *args: object, **kwargs: object) -> str:
        """Call the macro with what the template passed, recording the call."""
        # The engine types a macro by its synchronous call; in an async environment, calling
        # it returns an awaitable of what it renders.
        call = cast("Callable[..., Awaitable[str]]", self._macro)
        profile = self._recorder.enter("macro", self._template, self._name)
        try:
            return await call(*args, **kwargs)
        finally:
            self._recorder.leave(profile)

    def __getattr__(self, name: str) -> object:
        """Return the macro's own attribute: its ``name``, its ``arguments``."""
        return cast("object", getattr(self._macro, name))

    @override
    def __repr__(self) -> str:
        """Return what the macro prints as."""
        return repr(self._macro)
