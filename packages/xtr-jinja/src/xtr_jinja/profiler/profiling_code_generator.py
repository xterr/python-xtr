"""Compiling templates whose macros are recorded each time they are called."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from jinja2.compiler import CodeGenerator

from .profile import UNNAMED_TEMPLATE
from .profiler_extension import PROFILE_MACRO

if TYPE_CHECKING:
    from jinja2 import nodes
    from jinja2.compiler import Frame

__all__ = ["ProfilingCodeGenerator"]


@final
class ProfilingCodeGenerator(CodeGenerator):
    """Compiles each macro definition to hand the macro to the environment's profiling hook.

    The class an environment compiles its templates with when it profiles them. The hook is
    the one a :class:`~xtr_jinja.profiler.ProfilerExtension` sets on the environment; code
    compiled here runs on no environment without it.
    """

    @override
    def visit_Macro(self, node: nodes.Macro, frame: Frame) -> None:
        """Write the macro's definition, then the line replacing it with the recorded one.

        The macro is replaced wherever its definition put it: in the variable the template's
        own code calls it through and, for a macro defined at the top of a template, in the
        variables a block or an importing template reads it from.
        """
        super().visit_Macro(node, frame)
        macro = frame.symbols.ref(node.name)
        defined = f"context.vars[{node.name!r}] = {macro}" if frame.toplevel else macro
        template = self.name if self.name is not None else UNNAMED_TEMPLATE
        self.writeline(
            f"{defined} = environment.{PROFILE_MACRO}({macro}, {template!r}, {node.name!r})"
        )
