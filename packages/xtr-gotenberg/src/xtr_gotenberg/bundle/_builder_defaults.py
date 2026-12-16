"""The configured defaults, as the builder configurator sets them on each new builder."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

    from xtr_gotenberg.builder import AbstractBuilder

    from ._builder_options_config import BuilderOptionsConfig
    from .default_options_config import DefaultOptionsConfig
    from .pdf_default_options_config import PdfDefaultOptionsConfig
    from .screenshot_default_options_config import ScreenshotDefaultOptionsConfig

__all__ = ["builder_defaults"]

_WEBHOOK: Final = "webhook_configuration"


def builder_defaults(
    default_options: DefaultOptionsConfig,
) -> Mapping[type[AbstractBuilder[object, object]], Mapping[str, object]]:
    """Return the defaults set for each builder class, by option, as they are configured.

    The default webhook goes to every builder class taking one, unless its own defaults name
    another. An option left unset is left out, and so is a builder class with no default at
    all, so the configurator calls a setter only for a default that is set.

    Args:
        default_options: The defaults the application configured.

    Returns:
        What :class:`~xtr_gotenberg.configurator.BuilderConfigurator` takes: for each builder
        class with a default, each option's default by name, in the order its configuration
        declares them.
    """
    defaults: dict[type[AbstractBuilder[object, object]], Mapping[str, object]] = {}
    for options in (*_options_of(default_options.pdf), *_options_of(default_options.screenshot)):
        values = dict(_values(options, default_options.webhook))
        if values:
            defaults[options.builder_class] = values
    return defaults


def _options_of(
    group: PdfDefaultOptionsConfig | ScreenshotDefaultOptionsConfig,
) -> tuple[BuilderOptionsConfig, ...]:
    """Return the defaults ``group`` holds for each builder class, one field each."""
    # Each field holds the defaults of the builder its facade method makes.
    return tuple(
        cast("BuilderOptionsConfig", getattr(group, field.name))
        for field in dataclasses.fields(group)
    )


def _values(options: BuilderOptionsConfig, webhook: str | None) -> Iterator[tuple[str, object]]:
    """Produce each option ``options`` sets, with the default webhook where it sets none."""
    for field in dataclasses.fields(options):
        value = cast("object", getattr(options, field.name))
        if field.name == _WEBHOOK and value is None:
            value = webhook
        if value is not None:
            yield field.name, value
