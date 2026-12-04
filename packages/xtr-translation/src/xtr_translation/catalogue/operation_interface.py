"""What an operation comparing two catalogues answers to."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["OperationInterface"]


@runtime_checkable
class OperationInterface(Protocol):
    """Compares a source catalogue with a target one and keeps what it found.

    The first catalogue is the *source*. Per domain, the operation tells:

    * the messages valid once it has run (*all*);
    * the *new* ones — in *all* but not in the source;
    * the *obsolete* ones — in the source but no longer in *all*;

    and builds a *result* catalogue holding exactly *all*.

    Comparing what an extraction found in the code with what the translation files hold is the
    use it is made for: the new messages are those to translate, the obsolete ones those to drop.
    """

    def get_domains(self) -> list[str]:
        """Return the domains of both catalogues, each once.

        A domain's ICU bucket holding messages is listed too, under its ``+intl-icu`` name.
        """
        ...

    def get_messages(self, domain: str) -> dict[str, str]:
        """Return the messages of ``domain`` valid once the operation has run.

        Raises:
            InvalidArgumentError: If ``domain`` is not one of :meth:`get_domains`.
        """
        ...

    def get_new_messages(self, domain: str) -> dict[str, str]:
        """Return the messages of ``domain`` the source lacked.

        Raises:
            InvalidArgumentError: If ``domain`` is not one of :meth:`get_domains`.
        """
        ...

    def get_obsolete_messages(self, domain: str) -> dict[str, str]:
        """Return the messages of ``domain`` the source had and the operation dropped.

        Raises:
            InvalidArgumentError: If ``domain`` is not one of :meth:`get_domains`.
        """
        ...

    def get_result(self) -> MessageCatalogueInterface:
        """Return the catalogue holding every domain's valid messages."""
        ...
