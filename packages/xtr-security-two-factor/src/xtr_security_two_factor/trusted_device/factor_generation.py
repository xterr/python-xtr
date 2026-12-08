"""The generation of a user's second factors a trusted browser is bound to."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from enum import Enum
from typing import TYPE_CHECKING, cast, final, override

from xtr_security_core.user.password_digest import password_digest

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.repository.backup_code_repository_interface import (
        BackupCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )

__all__ = ["FactorGeneration"]


@final
class FactorGeneration:
    """Tells which generation of a user's second factors stands now, as one digest.

    A trusted browser is stored with the generation it was trusted under, and
    honoured only while that generation still stands. The digest covers what
    a user enrolled — the authenticator app, by the identifier it is stored
    under and when it was begun and confirmed; the set of backup codes, by
    when it was issued; the confirmed email address, by the identifier it is
    stored under and when it was confirmed — so enrolling an app or an
    address, replacing or removing either, or issuing new backup codes retires
    every browser the user trusted, without anyone having to remember to
    forget them. Spending the last backup code leaves no set, and retires them
    too. An app or an address begun and not confirmed yet changes nothing.

    The user's own properties named in ``signature_properties`` are covered
    as well — ``("password",)`` has a changed password retire them. Only a
    checksum of each value enters the digest, the one a session keeps of a
    password: what is stored beside a browser tells whether a property
    changed, and nothing of what it was.

    A factor the deployment does not keep is handed no repository, and
    weighs nothing.
    """

    __slots__ = (
        "_backup_code_repository",
        "_email_credential_repository",
        "_signature_properties",
        "_totp_credential_repository",
    )

    def __init__(
        self,
        *,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        signature_properties: Sequence[str] = (),
    ) -> None:
        """Weigh the factors kept in the repositories handed in, and the properties named.

        Args:
            totp_credential_repository: Where the authenticator-app enrolments
                are kept, or ``None`` when the deployment keeps none.
            backup_code_repository: Where the backup codes are kept, or
                ``None`` when the deployment keeps none.
            email_credential_repository: Where the email addresses are kept,
                or ``None`` when the deployment sends no code by email.
            signature_properties: The names of the user's properties a
                trusted browser is bound to besides the second factors.
        """
        self._totp_credential_repository = totp_credential_repository
        self._backup_code_repository = backup_code_repository
        self._email_credential_repository = email_credential_repository
        self._signature_properties = tuple(signature_properties)

    @override
    def __repr__(self) -> str:
        """Name the type and the properties weighed, never a value."""
        return f"{type(self).__name__}(signature_properties={self._signature_properties!r})"

    async def of(self, user: UserInterface, realm: str = "default") -> str:
        """Return the generation of ``user``'s second factors in ``realm`` standing now.

        Raises:
            InvalidArgumentError: When a property named in
                ``signature_properties`` is missing from the user, or holds a
                value no digest can render.
        """
        user_identifier = user.get_user_identifier()
        weighed: list[object] = [realm, user_identifier]
        if self._totp_credential_repository is not None:
            credential = await self._totp_credential_repository.find(realm, user_identifier)
            weighed.append(
                None
                if credential is None
                else [
                    credential.get_identifier(),
                    credential.get_created_at().isoformat(),
                    _instant(credential.get_confirmed_at()),
                ],
            )
        if self._backup_code_repository is not None:
            unused = await self._backup_code_repository.find_unused(realm, user_identifier)
            weighed.append(sorted({code.get_created_at().isoformat() for code in unused}))
        # Weighed after the others, and only when kept: a deployment that sends
        # no code by email keeps the generations its browsers were trusted under.
        if self._email_credential_repository is not None:
            address = await self._email_credential_repository.find(realm, user_identifier)
            weighed.append(
                None
                if address is None
                else [address.get_identifier(), _instant(address.get_confirmed_at())],
            )
        weighed.append([self._checksum_of(user, name) for name in self._signature_properties])
        encoded = json.dumps(weighed, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _checksum_of(user: UserInterface, property_name: str) -> str:
        """Return the checksum of the user's property ``property_name``.

        Raises:
            InvalidArgumentError: When the user carries no such property, or
                it holds a value no digest can render.
        """
        if not hasattr(user, property_name):
            raise InvalidArgumentError(
                f'The user "{type(user).__name__}" carries no property "{property_name}" to bind '
                "a trusted browser to; check trusted_device.signature_properties.",
            )
        # A dynamic read is untyped; the cast keeps an Any from flowing on.
        value = cast("object", getattr(user, property_name))
        return password_digest(_text_of(value, property_name))


def _instant(moment: date | None) -> str | None:
    """Return ``moment`` as the text the digest covers, or ``None``."""
    return None if moment is None else moment.isoformat()


def _text_of(value: object, property_name: str) -> str:
    """Render ``value`` as the text its checksum covers, or refuse it.

    Raises:
        InvalidArgumentError: When ``value`` is nothing a digest can render.
    """
    match value:
        case None:
            return ""
        case bool():
            return "1" if value else "0"
        case str() | int() | float():
            return str(value)
        case date():
            return value.isoformat()
        case Enum():
            # A member's value is untyped; the cast keeps an Any from flowing on.
            return str(cast("object", value.value))
        case _:
            raise InvalidArgumentError(
                f'The property "{property_name}" a trusted browser is bound to holds a '
                f"{type(value).__name__}, which has no text to bind it by.",
            )
