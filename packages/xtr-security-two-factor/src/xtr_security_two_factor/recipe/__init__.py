"""This directory holds the package's recipe: its manifest and the file it writes.

The recipe is what *Use in an application* in the README lists, written as
data: the bundle to list, the configuration module it writes, and the
variables it adds to ``.env`` with no value. An application applies it with
``xtr-recipes recipes:sync``, which finds this module through the
``xtr_recipes`` entry point.

Nothing is importable from here. The manifest and the template are read as
files, so a recipe is the same from a wheel as from a working tree.
"""

from __future__ import annotations

__all__: list[str] = []
