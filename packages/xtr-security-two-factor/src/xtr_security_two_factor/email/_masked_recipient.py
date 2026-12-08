"""Showing an address only as much as its owner recognises it by.

A page asking a sign-in for its emailed code tells where the code went, and the
sign-in asking has proven a password and nothing else: whoever holds the
password must not learn the whole address from it. The first letter of the
mailbox and of the domain, and the domain's last label, are enough for the
owner to recognise the address and too little for anyone else to use it.
"""

from __future__ import annotations

from typing import Final

__all__ = ["masked_recipient"]

_HIDDEN: Final = "***"
"""What stands for the letters an address is not shown with."""


def masked_recipient(recipient: str) -> str:
    """Return ``recipient`` masked: ``ada@example.com`` reads ``a***@e***.com``."""
    local, at, domain = recipient.rpartition("@")
    if not at:
        return _HIDDEN
    name, dot, last_label = domain.rpartition(".")
    shown_domain = f"{name[:1]}{_HIDDEN}.{last_label}" if dot else f"{domain[:1]}{_HIDDEN}"
    return f"{local[:1]}{_HIDDEN}@{shown_domain}"
