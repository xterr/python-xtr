"""A provider DSN whose scheme no installed factory serves."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .logic_error import LogicError

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["UnsupportedSchemeError"]


class UnsupportedSchemeError(LogicError):
    """No provider factory serves a DSN's scheme.

    The message names the scheme only, never the DSN, which carries credentials.

    Attributes:
        scheme: The scheme no factory serves.
        name: The provider that was being built, or ``None``.
        supported: The schemes that provider's factory does serve.
    """

    scheme: str
    name: str | None
    supported: tuple[str, ...]

    def __init__(self, scheme: str, name: str | None = None, supported: Sequence[str] = ()) -> None:
        """Explain why ``scheme`` has no provider.

        Args:
            scheme: The scheme of the DSN no factory serves.
            name: The provider that was being built, named in the message with ``supported``.
            supported: The schemes that are supported there.
        """
        self.scheme = scheme
        self.name = name
        self.supported = tuple(supported)
        message = f'The "{scheme}" scheme is not supported'
        if name and self.supported:
            listed = '", "'.join(self.supported)
            message += f'; supported schemes for translation provider "{name}" are: "{listed}"'
        super().__init__(f"{message}.")
