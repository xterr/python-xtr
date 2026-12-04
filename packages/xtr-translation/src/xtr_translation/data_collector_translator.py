"""A translator that keeps a record of every message it was asked for."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Protocol, final, override

from xtr_service_contracts import ResetInterface
from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from .translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    import os
    from collections.abc import Callable, Mapping

    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["DataCollectorTranslator"]


class _WrappedTranslator(
    TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface, Protocol
):
    """A translator that holds its catalogues and follows a locale."""


@final
class DataCollectorTranslator(
    TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface, ResetInterface
):
    """Translates through another translator, recording each message and how it resolved.

    What a profiler shows for a request: each message asked for, the translation returned,
    and whether the locale's catalogue defined it (:attr:`MESSAGE_DEFINED`), a fallback locale
    did (:attr:`MESSAGE_EQUALS_FALLBACK`, with that locale), or nothing did
    (:attr:`MESSAGE_MISSING`). :meth:`reset` forgets the record between units of work.
    """

    MESSAGE_DEFINED: Final = 0
    MESSAGE_MISSING: Final = 1
    MESSAGE_EQUALS_FALLBACK: Final = 2

    __slots__ = ("_messages", "_on_collect", "_translator")

    def __init__(
        self,
        translator: _WrappedTranslator,
        on_collect: Callable[[dict[str, object]], None] | None = None,
    ) -> None:
        """Wrap ``translator``, starting with nothing recorded.

        Given ``on_collect``, each record goes there instead of into this translator's own
        list — a profiler keeping each request's records apart from the others served at the
        same time.
        """
        self._translator = translator
        self._on_collect = on_collect
        self._messages: list[dict[str, object]] = []

    @override
    async def reset(self) -> None:
        self._messages = []

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        translated = self._translator.trans(id, parameters, domain, locale)
        self._collect(id, translated, dict(parameters or {}), domain or "messages", locale)
        return translated

    @override
    def set_locale(self, locale: str) -> None:
        self._translator.set_locale(locale)

    @override
    def get_locale(self) -> str:
        return self._translator.get_locale()

    @override
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        return self._translator.get_catalogue(locale)

    @override
    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return self._translator.get_catalogues()

    def warm_up(self, cache_dir: str | os.PathLike[str]) -> list[str]:
        """Warm the wrapped translator's cache, when it keeps one.

        Returns:
            The files the wrapped translator wrote; none when it has no cache to warm.
        """
        warm_up: Callable[[str | os.PathLike[str]], list[str]] | None = getattr(
            self._translator, "warm_up", None
        )
        return [] if warm_up is None else warm_up(cache_dir)

    def get_fallback_locales(self) -> list[str]:
        """Return the wrapped translator's fallback locales, or none when it has no such list."""
        fallback_locales: Callable[[], list[str]] | None = getattr(
            self._translator, "get_fallback_locales", None
        )
        return [] if fallback_locales is None else fallback_locales()

    def get_global_parameters(self) -> dict[str, object]:
        """Return the wrapped translator's global parameters, or none when it has none."""
        global_parameters: Callable[[], Mapping[str, object]] | None = getattr(
            self._translator, "get_global_parameters", None
        )
        return {} if global_parameters is None else dict(global_parameters())

    def get_collected_messages(self) -> list[dict[str, object]]:
        """Return a record per message translated since the last reset, in order.

        Each holds ``locale`` (of the catalogue asked), ``fallback_locale`` (the locale that
        defined it, when one in the fallback chain did), ``domain``, ``id``, ``translation``,
        ``parameters``, ``state`` (one of the ``MESSAGE_*`` constants) and
        ``trans_choice_number`` (the ``%count%`` parameter when it is a number).
        """
        return list(self._messages)

    def _collect(
        self,
        id: str,  # noqa: A002 — as in trans.
        translation: str,
        parameters: dict[str, object],
        domain: str,
        locale: str | None,
    ) -> None:
        """Record how ``id`` resolved in the catalogue of ``locale``."""
        catalogue = self._translator.get_catalogue(locale)
        fallback_locale: str | None = None
        if catalogue.defines(id, domain):
            state = self.MESSAGE_DEFINED
        elif catalogue.has(id, domain):
            state = self.MESSAGE_EQUALS_FALLBACK
            fallback = catalogue.get_fallback_catalogue()
            while fallback is not None:
                if fallback.defines(id, domain):
                    fallback_locale = fallback.get_locale()
                    break
                fallback = fallback.get_fallback_catalogue()
        else:
            state = self.MESSAGE_MISSING
        record: dict[str, object] = {
            "locale": catalogue.get_locale(),
            "fallback_locale": fallback_locale,
            "domain": domain,
            "id": id,
            "translation": translation,
            "parameters": parameters,
            "state": state,
            "trans_choice_number": _numeric(parameters.get("%count%")),
        }
        if self._on_collect is None:
            self._messages.append(record)
        else:
            self._on_collect(record)


def _numeric(count: object) -> object:
    """Return ``count`` when it is a number or a string spelling one, else ``None``."""
    if isinstance(count, bool):
        return None
    if isinstance(count, int | float):
        return count
    if isinstance(count, str) and count == count.strip():
        try:
            _ = float(count)
        except ValueError:
            return None
        return count
    return None
