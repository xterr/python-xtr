"""Configuration for :class:`~xtr_translation.bundle.translation_bundle.TranslationBundle`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import final

from xtr_translation.exception import InvalidArgumentError

from .global_parameter_config import GlobalParameterConfig
from .provider_config import ProviderConfig
from .pseudo_localization_config import PseudoLocalizationConfig

__all__ = ["TranslationConfig"]


@final
@dataclass(frozen=True, slots=True)
class TranslationConfig:
    """What an application may change about translating.

    The locale translated into, and the locales an application has, are the request
    locale's: ``default_locale`` and ``enabled_locales`` of the http kernel bundle, when it
    is active — else ``en``, and every locale.

    Attributes:
        enabled: Whether translations are loaded at all. Disabled, the translator returns
            each message as written, its parameters filled in.
        fallbacks: The locales a missing message is looked up in after the locale's own
            parents; the default locale when empty.
        logging: Whether every message missing from its locale is logged, on the
            ``translation`` channel, when the logging bundle is active.
        cache_dir: Where each locale's catalogue is kept once built; ``None`` keeps them in
            memory only.
        default_path: The application's translations directory; read last, so its messages
            win, and the one the commands write to.
        paths: More translation directories, read after every active bundle's own
            ``translations`` directory and before ``default_path``.
        code_paths: The source directories the extract and debug commands search for the
            messages the code uses.
        pseudo_localization: Translations disguised to show where a layout breaks.
        providers: The translation providers the push and pull commands use, by name.
        globals: Parameters every translation can use, by name: a string, or a
            :class:`GlobalParameterConfig`.

    Raises:
        InvalidArgumentError: When a global parameter sets both or neither of ``value`` and
            ``message``, or a provider names no DSN.
    """

    enabled: bool = True
    fallbacks: tuple[str, ...] = ()
    logging: bool = False
    cache_dir: str | None = "%kernel.cache_dir%/translations"
    default_path: str = "%kernel.project_dir%/translations"
    paths: tuple[str, ...] = ()
    code_paths: tuple[str, ...] = ()
    pseudo_localization: PseudoLocalizationConfig = field(default_factory=PseudoLocalizationConfig)
    providers: Mapping[str, ProviderConfig] = field(default_factory=dict[str, ProviderConfig])
    globals: Mapping[str, str | GlobalParameterConfig] = field(
        default_factory=dict[str, str | GlobalParameterConfig]
    )

    def __post_init__(self) -> None:
        """Refuse a global parameter that is neither a value nor a message, and a bare provider."""
        for name, parameter in self.globals.items():
            if isinstance(parameter, GlobalParameterConfig) and (
                (parameter.value is None) == (parameter.message is None)
            ):
                message = (
                    f'globals["{name}"] must set exactly one of value and message, or be a string'
                )
                raise InvalidArgumentError(message)
        for name, provider in self.providers.items():
            if not provider.dsn:
                message = f'providers["{name}"].dsn must name a provider'
                raise InvalidArgumentError(message)
