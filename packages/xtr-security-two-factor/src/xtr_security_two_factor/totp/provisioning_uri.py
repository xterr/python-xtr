"""Writing the ``otpauth://`` URI an authenticator app is enrolled with."""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING
from urllib.parse import quote

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError

if TYPE_CHECKING:
    from .totp_configuration import TotpConfiguration

__all__ = ["provisioning_uri"]

#: The shape every authenticator app reads without being told: left out of the URI.
_DEFAULT_ALGORITHM = "sha1"
_DEFAULT_DIGITS = 6
_DEFAULT_PERIOD = 30


def provisioning_uri(
    configuration: TotpConfiguration,
    account_name: str,
    *,
    issuer: str | None = None,
    server_name: str | None = None,
) -> str:
    """Return the ``otpauth://totp/`` URI enrolling an app with ``configuration``.

    The label is ``issuer:account`` — the account written ``account@server_name``
    when a server name is given — and the query carries the secret in base32,
    unpadded, and the issuer again, as the apps expect. The hash, the digits
    and the period are written only when they are not the defaults: several
    apps refuse a URI carrying them, or ignore them and show codes of the
    default shape regardless. Every part is percent-encoded, a space as
    ``%20``, never ``+``.

    The URI carries the secret: show it once — as a QR code the application
    draws, or as text — and never log or store it.

    Args:
        configuration: The secret and the shape of the codes.
        account_name: Who the codes are for, as the app shows it.
        issuer: Whose account it is, as the app shows it — the application's
            name.
        server_name: Written after the account, behind an ``@``, to tell
            apart accounts of one name on several servers.

    Raises:
        InvalidArgumentError: When the account name is empty, or a part of the
            label holds a colon, which separates the issuer from the account.
    """
    if account_name == "":
        raise InvalidArgumentError("An authenticator app is enrolled for a non-empty account name.")
    account = account_name if server_name is None else f"{account_name}@{server_name}"
    for part, value in (("account name", account), ("issuer", issuer)):
        if value is not None and ":" in value:
            raise InvalidArgumentError(
                f"The {part} of an authenticator app's label holds no colon: the colon separates "
                "the issuer from the account.",
            )
    label = quote(account, safe="@")
    if issuer is not None:
        label = f"{_quoted(issuer)}:{label}"
    secret = base64.b32encode(configuration.secret).decode("ascii").rstrip("=")
    parameters = [("secret", secret)]
    if issuer is not None:
        parameters.append(("issuer", issuer))
    if configuration.algorithm != _DEFAULT_ALGORITHM:
        parameters.append(("algorithm", configuration.algorithm.upper()))
    if configuration.digits != _DEFAULT_DIGITS:
        parameters.append(("digits", str(configuration.digits)))
    if configuration.period != _DEFAULT_PERIOD:
        parameters.append(("period", str(configuration.period)))
    query = "&".join(f"{name}={_quoted(value)}" for name, value in parameters)

    return f"otpauth://totp/{label}?{query}"


def _quoted(value: str) -> str:
    """Return ``value`` percent-encoded, every reserved character and a space included."""
    return quote(value, safe="")
