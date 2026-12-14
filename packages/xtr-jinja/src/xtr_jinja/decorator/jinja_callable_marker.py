"""What the template-callable decorators record on the method they mark."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal, cast, final

from xtr_jinja.exception import LogicError

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["JINJA_CALLABLES_ATTRIBUTE", "JinjaCallableKind", "JinjaCallableMarker"]

type JinjaCallableKind = Literal["filter", "function", "test"]
"""Where a marked method is reached from a template: ``x|name``, ``name(x)`` or ``x is name``."""

JINJA_CALLABLES_ATTRIBUTE: Final = "__xtr_jinja_callables__"
"""The attribute holding, on a marked method, every marker attached to it, in order."""


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class JinjaCallableMarker:
    """One filter, function or test a method of a service is declared as.

    A method may carry several — under different names, or of different kinds.

    Attributes:
        kind: Whether templates reach the method as a filter, a function or a test.
        name: The name templates use; the method's name when ``None``.
        needs_context: Pass the render context as the first argument.
        needs_environment: Pass the environment as the first argument.
        is_safe: Mark the result safe, so autoescaping leaves the markup it holds as is.

    Raises:
        LogicError: If both the context and the environment are asked for — only one can be
            passed, and the context carries the environment — or a test is marked safe, which
            would turn its truth value into a string, true whatever it says.
    """

    kind: JinjaCallableKind
    name: str | None = None
    needs_context: bool = False
    needs_environment: bool = False
    is_safe: bool = False

    def __post_init__(self) -> None:
        """Refuse the combinations a template could not call correctly."""
        if self.needs_context and self.needs_environment:
            raise LogicError(
                "A template callable takes needs_context or needs_environment, not both: "
                "the context passed with needs_context carries the environment."
            )
        if self.kind == "test" and self.is_safe:
            raise LogicError("A template test returns a truth value; is_safe has no meaning.")

    def attach_to[F: Callable[..., object]](self, method: F) -> F:
        """Record this marker on ``method``, after the markers it already carries.

        Raises:
            LogicError: If ``method`` is not defined in a class: only a service's methods
                reach templates.
        """
        qualname: str = getattr(method, "__qualname__", "")
        owner, _, _ = qualname.rpartition(".")
        if not owner or owner.endswith("<locals>"):
            raise LogicError(
                f"A jinja {self.kind} is declared on a method of a service class; "
                f"{qualname or method!r} is a function."
            )
        setattr(method, JINJA_CALLABLES_ATTRIBUTE, (*JinjaCallableMarker.attached_to(method), self))
        return method

    @staticmethod
    def attached_to(method: object) -> tuple[JinjaCallableMarker, ...]:
        """Return the markers attached to ``method``, in the order they were attached."""
        found: object = getattr(method, JINJA_CALLABLES_ATTRIBUTE, ())
        if not isinstance(found, tuple):
            return ()
        entries = cast("tuple[object, ...]", found)
        return tuple(entry for entry in entries if isinstance(entry, JinjaCallableMarker))
