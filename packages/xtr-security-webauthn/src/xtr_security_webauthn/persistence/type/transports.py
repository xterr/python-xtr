"""The column a passkey's transports are kept in, one text naming each."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from sqlalchemy import String
from sqlalchemy.types import TypeDecorator

from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport

if TYPE_CHECKING:
    from sqlalchemy import Dialect

__all__ = ["Transports"]

_SEPARATOR = ","
"""What parts one transport's name from the next: no name holds one."""


@final
class Transports(TypeDecorator[tuple[AuthenticatorTransport, ...]]):
    """Stores how the browser reached an authenticator as the names, comma-separated, in order.

    A passkey has a handful of transports at most, read and written whole with
    the record and never queried apart, so one short text keeps them on every
    database — none needs an array type or a table of its own — and reads back
    in the order the browser reported them, which is the order a sign-in
    offers them again.
    """

    impl = String(64)
    cache_ok = True

    @override
    def process_bind_param(
        self, value: tuple[AuthenticatorTransport, ...] | None, dialect: Dialect
    ) -> str | None:
        """Write the transports' names, comma-separated; none as empty text."""
        del dialect
        if value is None:
            return None

        return _SEPARATOR.join(transport.value for transport in value)

    @override
    def process_result_value(
        self, value: str | None, dialect: Dialect
    ) -> tuple[AuthenticatorTransport, ...] | None:
        """Read the transports back from their names, in the order written."""
        del dialect
        if value is None:
            return None

        return tuple(AuthenticatorTransport(name) for name in value.split(_SEPARATOR) if name)
