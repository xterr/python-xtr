"""A translator that shows which domain it was asked to look a message up in."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation_contracts import TranslatorInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["DomainNamingTranslator"]


@final
class DomainNamingTranslator(TranslatorInterface):
    """Translates a message by naming its domain before it, its parameters written in."""

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        del locale
        written = id
        for name, value in (parameters or {}).items():
            written = written.replace(name, str(value))
        return f"{domain}: {written}"

    @override
    def get_locale(self) -> str:
        return "en"
