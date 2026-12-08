"""Reading an address as the mailbox it delivers to, so two spellings of one count once.

The limit on the enrolment codes one address is sent counts per mailbox, not
per spelling: a mailbox read otherwise would buy a fresh count each time. So the
domain is written as the mail system routes it — in ASCII, an international
name in its punycode form, through the very rules the shipped mailer writes
addresses by — the local part is read without the quotes it may be written in,
both are lower-cased, and a ``+tag`` of the local part, which most mailboxes
deliver as if absent, is dropped.
"""

from __future__ import annotations

import re
from typing import Final

__all__ = ["mailbox_of"]

_QUOTED_PAIR: Final = re.compile(r"\\(.)")
"""A character a quoted local part escapes with a backslash."""


def mailbox_of(recipient: str) -> str:
    """Return the mailbox ``recipient`` delivers to, as the limits count it.

    ``Ada+codes@BÜCHER.de`` reads ``ada@xn--bcher-kva.de``. Text that is no
    address is read as it stands, lower-cased.
    """
    local, at, domain = _encoded(recipient.strip()).rpartition("@")
    if not at:
        return domain.lower()
    return f"{_unquoted(local).lower().partition('+')[0]}@{domain.lower()}"


def _encoded(recipient: str) -> str:
    """Return ``recipient`` with its domain in ASCII, or as it stands when it cannot be."""
    try:
        from xtr_mime import Address  # noqa: PLC0415 -- the mailer extra is optional
        from xtr_mime.exception import (  # noqa: PLC0415 -- as above
            InvalidArgumentError,
            RfcComplianceError,
        )
    except ModuleNotFoundError:
        return recipient
    try:
        return Address(recipient).get_encoded_address()
    except InvalidArgumentError, RfcComplianceError:
        return recipient


def _unquoted(local: str) -> str:
    """Return the local part ``local`` without the quotes it is written in, if any."""
    if len(local) > 1 and local.startswith('"') and local.endswith('"'):
        return _QUOTED_PAIR.sub(r"\1", local[1:-1])
    return local
