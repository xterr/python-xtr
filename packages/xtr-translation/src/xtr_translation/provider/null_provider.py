"""The provider that keeps nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation.translator_bag import TranslatorBag

from .provider_interface import ProviderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_translation.translator_bag_interface import TranslatorBagInterface

__all__ = ["NullProvider"]


@final
class NullProvider(ProviderInterface):
    """Accepts every write and delete and holds nothing to read.

    Configured as ``null://null``, it lets the pull and push commands run where no
    translation service is set up — in development or a test.
    """

    __slots__ = ()

    @override
    def __str__(self) -> str:
        return "null"

    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        return

    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        return TranslatorBag()

    @override
    async def delete(self, translator_bag: TranslatorBagInterface) -> None:
        return
