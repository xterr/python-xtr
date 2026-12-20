"""One tag loading a built file: a module script, a stylesheet or a module preload."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal, assert_never, final

from markupsafe import Markup, escape

from xtr_asset.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["Tag", "TagKind"]

type TagKind = Literal["script", "stylesheet", "modulepreload"]
"""What a tag does with its file: run it as a module, apply it, or fetch it ahead of its import."""

_ATTRIBUTE_NAME: Final = re.compile(r"""[^\s"'<>/=\x00-\x1f\x7f]+""")
"""An attribute name markup cannot break out of: no space, quote, ``<``, ``>``, ``/`` or ``=``."""


@final
@dataclass(frozen=True, slots=True)
class Tag:
    """One tag loading a built file: a module script, a stylesheet or a module preload.

    ``attributes`` follow the ones saying what the tag is — ``type`` and
    ``src`` for a script, ``rel`` and ``href`` for a link — which they cannot
    replace: a tag loading something else is not this one. A value is
    escaped; ``True`` writes the name alone, and ``False`` or ``None`` leaves
    the attribute out, so a template can switch one off.

    Attributes:
        kind: What the tag does with the file.
        url: Where the browser fetches the file.
        attributes: Every other attribute, in the order written.

    Raises:
        InvalidArgumentError: When an attribute name could break out of the
            tag.
    """

    kind: TagKind
    url: str
    attributes: Mapping[str, str | bool | None]

    def __post_init__(self) -> None:
        """Refuse an attribute name that is not one, before it reaches a page."""
        for name in self.attributes:
            if _ATTRIBUTE_NAME.fullmatch(name) is None:
                raise InvalidArgumentError(
                    f"{name!r} is not an attribute name: it is empty, or holds a space, a "
                    "quote, <, >, / or ="
                )

    def render(self) -> Markup:
        """Return the tag, its values escaped, as markup a template writes as is."""
        match self.kind:
            case "script":
                element, closing, own = "script", "</script>", {"type": "module", "src": self.url}
            case "stylesheet":
                element, closing, own = "link", "", {"rel": "stylesheet", "href": self.url}
            case "modulepreload":
                element, closing, own = "link", "", {"rel": "modulepreload", "href": self.url}
            case _:  # pragma: no cover -- exhaustive over the kinds a tag has
                assert_never(self.kind)
        written = [
            attribute
            for name, value in (
                *own.items(),
                *((name, value) for name, value in self.attributes.items() if name not in own),
            )
            if (attribute := _attribute(name, value)) is not None
        ]
        return Markup(f"<{element} {' '.join(written)}>{closing}")  # noqa: S704 -- every value is escaped


def _attribute(name: str, value: str | bool | None) -> str | None:
    """Return ``name`` written with ``value``, alone for ``True``; ``None`` to leave it out."""
    match value:
        case True:
            return name
        case False | None:
            return None
        case str():
            return f'{name}="{escape(value)}"'
        case _:  # pragma: no cover -- exhaustive over the values an attribute takes
            assert_never(value)
