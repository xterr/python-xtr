"""A translator that logs the messages it could not find."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, final, override

from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from .translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_logging_contracts import LoggerInterface

    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["LoggingTranslator"]


class _WrappedTranslator(
    TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface, Protocol
):
    """A translator that holds its catalogues and follows a locale."""


@final
class LoggingTranslator(TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface):
    """Translates through another translator, logging each message its locale lacks.

    A message read from a fallback locale is logged for debugging, one found nowhere as a
    warning — each with its id, domain and the locale asked for, so the gaps of a catalogue
    show up in the logs of the pages that hit them. A change of locale is logged for debugging.
    """

    __slots__ = ("_logger", "_translator")

    def __init__(self, translator: _WrappedTranslator, logger: LoggerInterface) -> None:
        """Wrap ``translator``, logging to ``logger``."""
        self._translator = translator
        self._logger = logger

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        translated = self._translator.trans(id, parameters, domain, locale)
        self._log(id, domain or "messages", locale)
        return translated

    @override
    def set_locale(self, locale: str) -> None:
        previous = self._translator.get_locale()
        self._translator.set_locale(locale)
        if previous == locale:
            return
        self._logger.debug(
            'The locale of the translator has changed from "{previous}" to "{locale}".',
            {"previous": previous, "locale": locale},
        )

    @override
    def get_locale(self) -> str:
        return self._translator.get_locale()

    @override
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        return self._translator.get_catalogue(locale)

    @override
    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return self._translator.get_catalogues()

    def get_fallback_locales(self) -> list[str]:
        """Return the wrapped translator's fallback locales, or none when it has no such list."""
        fallback_locales: Callable[[], list[str]] | None = getattr(
            self._translator, "get_fallback_locales", None
        )
        return [] if fallback_locales is None else fallback_locales()

    def _log(self, id: str, domain: str, locale: str | None) -> None:  # noqa: A002 — as in trans.
        """Log ``id`` when the catalogue of ``locale`` does not define it itself."""
        catalogue = self._translator.get_catalogue(locale)
        if catalogue.defines(id, domain):
            return
        context = {"id": id, "domain": domain, "locale": catalogue.get_locale()}
        if catalogue.has(id, domain):
            self._logger.debug("Translation found in a fallback catalogue.", context)
        else:
            self._logger.warning("Translation not found.", context)
