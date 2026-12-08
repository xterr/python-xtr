"""Reading the address a user enrols for codes by email, as the mailer will write it.

An address is checked by the very rules the shipped mailer writes addresses by —
xtr-mime's, which the package's ``mailer`` extra installs — so an address
enrolled is one an email can be sent to. The extra is optional, and imported
only when an address is enrolled: a deployment sending codes through a mailer
of its own installs it for this.
"""

from __future__ import annotations

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.exception.invalid_recipient_error import InvalidRecipientError

__all__ = ["enrolled_address"]


def enrolled_address(typed: str) -> str:
    """Return the address ``typed`` names, its domain in lower case.

    The mailbox keeps the case it was typed in — a server may tell two
    mailboxes apart by it — and the domain, which no server does, is written
    in lower case, so one address is enrolled one way.

    Raises:
        InvalidRecipientError: When ``typed`` is not an email address.
        InvalidConfigurationError: When xtr-mime is not installed.
    """
    try:
        from xtr_mime import Address  # noqa: PLC0415 -- the mailer extra is optional
        from xtr_mime.exception import (  # noqa: PLC0415 -- as above
            InvalidArgumentError,
            RfcComplianceError,
        )
    except ModuleNotFoundError as missing:
        raise InvalidConfigurationError(
            "An address is enrolled for codes by email, and the rules it is checked by come with "
            'the package\'s mailer extra: uv add "xtr-security-two-factor[mailer]".',
        ) from missing
    try:
        address = Address(typed.strip()).get_address()
    except (InvalidArgumentError, RfcComplianceError) as refused:
        raise InvalidRecipientError("The address enrolled is not an email address.") from refused
    local, _, domain = address.rpartition("@")
    return f"{local}@{domain.lower()}"
