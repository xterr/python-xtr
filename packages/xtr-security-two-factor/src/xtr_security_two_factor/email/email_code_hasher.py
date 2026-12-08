"""Keeping an emailed code as a keyed hash, bound to what it was sent for."""

from __future__ import annotations

import hmac
from hashlib import sha256
from typing import TYPE_CHECKING, Final, final, override

from ._email_secrets import NO_OTHER_SECRETS, email_secrets_of

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

__all__ = ["EmailCodeHasher"]

_DOMAIN: Final = "two_factor_email|v1|"
"""What every hashed code starts with, so no other keyed hash made with the secret is one."""

_SEPARATOR: Final = "|"
"""What separates the fields a code is hashed with."""


@final
class EmailCodeHasher:
    """Hashes an emailed code under the configured secret, and tells a typed one from its hash.

    A code is a few digits: kept as it is, or as a plain hash of so few, a
    copy of the store would hand anyone the codes in flight. So it is kept as
    an HMAC-SHA256 under a secret the store never holds, of the code and of
    what it was sent for — its purpose, realm, user and identifier — so a hash
    is good only in the row it was written for.

    The secrets are checked the first time a code is hashed or checked, not
    when this is built: the step builds and boots without them, and the first
    code sent or typed names the setting. The first secret hashes; every one
    checks, so a secret is replaced without losing a code in flight. A check
    is constant-time.
    """

    __slots__ = ("_other_secrets", "_secret", "_secrets")

    def __init__(
        self,
        secret: str | Sequence[str] | None,
        *,
        other_secrets: Mapping[str, Sequence[str]] = NO_OTHER_SECRETS,
    ) -> None:
        """Hash with ``secret``, the first of them when it names several.

        Args:
            secret: What ``email.secret`` holds.
            other_secrets: The secrets the step's other settings hold, by
                setting name, none of which the email secret may be.
        """
        self._secret = secret
        self._other_secrets = other_secrets
        self._secrets: tuple[str, ...] | None = None

    @override
    def __repr__(self) -> str:
        """Name the type; never a secret."""
        return f"{type(self).__name__}()"

    def hash(
        self,
        code: str,
        *,
        purpose: str,
        realm: str,
        user_identifier: str,
        identifier: str,
    ) -> str:
        """Return the keyed hash ``code`` is stored as, bound to the fields given.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        message = _message(code, purpose, realm, user_identifier, identifier)
        return _digest(self._held()[0], message)

    def verify(  # noqa: PLR0913 -- the hash, the code and every field it is bound to
        self,
        code_hash: str,
        code: str,
        *,
        purpose: str,
        realm: str,
        user_identifier: str,
        identifier: str,
    ) -> bool:
        """Tell whether ``code``, typed for the fields given, is the one ``code_hash`` was made of.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        message = _message(code, purpose, realm, user_identifier, identifier)
        matched = False
        for secret in self._held():
            matched |= hmac.compare_digest(_digest(secret, message), code_hash)
        return matched

    def _held(self) -> tuple[str, ...]:
        """Return the secrets, checked the first time they are needed."""
        if self._secrets is None:
            self._secrets = email_secrets_of(self._secret, self._other_secrets)
        return self._secrets


def _message(code: str, purpose: str, realm: str, user_identifier: str, identifier: str) -> bytes:
    """Return what a code is hashed as: the domain, then every field it is bound to."""
    return (_DOMAIN + _SEPARATOR.join((purpose, realm, user_identifier, identifier, code))).encode()


def _digest(secret: str, message: bytes) -> str:
    """Return the HMAC-SHA256 of ``message`` under ``secret``, in hexadecimal."""
    return hmac.new(secret.encode(), message, sha256).hexdigest()
