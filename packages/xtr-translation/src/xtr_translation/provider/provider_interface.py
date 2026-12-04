"""What a remote translation service is reached through."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, override, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_translation.translator_bag import TranslatorBag
    from xtr_translation.translator_bag_interface import TranslatorBagInterface

__all__ = ["ProviderInterface"]


@runtime_checkable
class ProviderInterface(Protocol):
    """Pushes catalogues to a translation service, pulls them back, and deletes them there.

    ``str()`` of a provider names it — the service and where it is reached — without any
    credential, so it is safe in logs and command output.
    """

    @override
    def __str__(self) -> str:
        """Name the provider, without any credential."""
        ...

    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        """Send the messages of ``translator_bag`` to the service.

        A message only the bag holds is created there; one both hold takes the bag's text; one
        only the service holds is kept.

        Args:
            translator_bag: The catalogues to send, one per locale.
        """
        ...

    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        """Fetch what the service holds for ``domains`` in ``locales``.

        Args:
            domains: The domains to fetch.
            locales: The locales to fetch.

        Returns:
            A bag with a catalogue per locale fetched.
        """
        ...

    async def delete(self, translator_bag: TranslatorBagInterface) -> None:
        """Remove the messages of ``translator_bag`` from the service.

        Args:
            translator_bag: The catalogues whose messages are removed, one per locale.
        """
        ...
