"""Where a ceremony's options wait for its response."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn.options_storage.options_item import OptionsItem

__all__ = ["OptionsStorageInterface"]


@runtime_checkable
class OptionsStorageInterface(Protocol):
    """Keeps the options a ceremony issued until the response comes back, and hands them back.

    A response is matched to its options by the challenge it signed, which the
    browser chose nothing of: the item is found by that alone, compared in
    constant time. An item is handed back at most once by one storage, and
    never once it has ended.
    """

    async def store(self, request: ServerRequestInterface, item: OptionsItem) -> None:
        """Keep ``item``, which ``request`` issued.

        Raises:
            InvalidConfigurationError: When the storage cannot keep anything
                for ``request`` — a session storage on a request in no session.
        """
        ...

    async def take(self, request: ServerRequestInterface, challenge: bytes) -> OptionsItem | None:
        """Hand back the item whose options carry ``challenge``, and forget it.

        Returns:
            The item, or ``None`` when none carries the challenge, it has
            ended, or another taker holds it.
        """
        ...
