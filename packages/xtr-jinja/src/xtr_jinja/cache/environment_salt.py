"""The salt that keeps compiled templates apart between differently configured environments."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

import jinja2

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["environment_salt"]


def environment_salt(  # noqa: PLR0913 — every argument is keyword-only, one per part of the salt
    *,
    enable_async: bool,
    options: Mapping[str, object],
    autoescape_id: str,
    code_generator: str,
    extensions: Sequence[str],
    callables: Sequence[str],
) -> str:
    """Return a digest of everything that shapes the code a template compiles to.

    The engine keys a compiled template by its name and source only, so two environments
    sharing a cache directory — or one environment restarted with ``trim_blocks`` flipped,
    or with a filter now asking for the context — would load each other's code and render
    with settings that no longer apply. Salting every key with this digest gives each
    configuration its own entries. The engine's version is part of it because its code
    generator changes between releases; the Python version is not, since each cached file
    already records the one that wrote it.

    The digest is stable across runs: options, extensions and callables are sorted, and
    every value is written with ``repr`` so no value can pass for a separator or another
    entry. A value whose ``repr`` changes from run to run only costs cache hits, never
    correctness.

    Args:
        enable_async: Whether templates compile to coroutines.
        options: The lexer and compiler settings, such as ``trim_blocks`` and
            ``lstrip_blocks``, by name.
        autoescape_id: A stable name for the autoescape setting or the strategy deciding it.
        code_generator: The qualified name of the code generator class.
        extensions: The dotted names of the engine extensions loaded.
        callables: A description of each filter, test and function, of what the compiler
            reads of it — such as ``"filter:shout:context:sync"``.

    Returns:
        A hexadecimal SHA-256 digest.
    """
    lines = [
        f"jinja2={jinja2.__version__!r}",
        f"enable_async={enable_async!r}",
        f"autoescape={autoescape_id!r}",
        f"code_generator={code_generator!r}",
        *(f"option:{name!r}={options[name]!r}" for name in sorted(options)),
        *(f"extension:{name!r}" for name in sorted(extensions)),
        *(f"callable:{description!r}" for description in sorted(callables)),
    ]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()
