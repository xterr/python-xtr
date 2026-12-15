"""The defaults an application configures for the options of each builder.

A :class:`BuilderConfigurator` holds them, by builder class, and sets them on each new
builder before it is handed out.
"""

from __future__ import annotations

from .builder_configurator import BuilderConfigurator

__all__ = ["BuilderConfigurator"]
