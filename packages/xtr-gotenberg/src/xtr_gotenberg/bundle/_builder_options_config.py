"""What the defaults configured for the builders of one class have in common."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from xtr_gotenberg.builder import AbstractBuilder

__all__ = ["BuilderOptionsConfig"]


@dataclass(frozen=True, slots=True, kw_only=True)
class BuilderOptionsConfig:
    """The defaults every builder of one class starts from, before the code making it sets any.

    Each field gives a default to the builder's setter of the same name — see that setter for
    what it takes, and what Gotenberg does with it. A setter taking any number of values takes
    a tuple of them, each given to it as one value. ``None``, the default of every field,
    leaves the option to the builder: its setter is not called.

    A default is checked as the configuration is made, as the setter checks it, so one every
    builder would refuse fails there, naming the option. A setter given its value later still
    replaces the default.

    Attributes:
        builder_class: The builder class the defaults are set on.
    """

    builder_class: ClassVar[type[AbstractBuilder[object, object]]]
