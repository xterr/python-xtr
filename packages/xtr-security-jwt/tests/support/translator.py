"""A translator reading a fixed catalogue, for the tests that render a failure."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation_contracts import TranslatorMixin

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["CatalogueTranslator"]


@final
class CatalogueTranslator(TranslatorMixin):
    """Translates a message its catalogue holds for the domain asked for; any other stays.

    The catalogue maps a domain to its messages, each keyed by the message it translates.
    Parameters, plural forms and the locale are the mixin's, so the fake keeps the whole
    contract a real translator keeps.
    """

    def __init__(self, catalogue: Mapping[str, Mapping[str, str]] | None = None) -> None:
        self._catalogue: Mapping[str, Mapping[str, str]] = catalogue or {}

    @override
    def trans(
        self,
        id: str | None,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        messages = self._catalogue.get(domain or "messages", {})
        translated = None if id is None else messages.get(id, id)
        return super().trans(translated, parameters, domain, locale)
