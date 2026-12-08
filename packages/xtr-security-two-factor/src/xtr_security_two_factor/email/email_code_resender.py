"""Sending a pending sign-in's emailed code again, on the user's asking."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose

from ._codes import confirmed_credential, resend_result_of
from ._masked_recipient import masked_recipient

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    from .code_generator_interface import CodeGeneratorInterface
    from .email_resend_result import EmailResendResult

__all__ = ["EmailCodeResender"]

_SIGN_IN: Final = EmailAuthCodePurpose.SIGN_IN
"""The purpose of every code this sends again."""


@final
class EmailCodeResender:
    """Sends a pending sign-in's code again, and tells how long until it may be.

    An email gets lost, lands in a spam folder, or takes longer than the user
    waits: the code form offers to send the code again, and this is what it
    asks. A code sent again is a fresh one, sent to the address the user
    confirmed, and it spends the one sent before — one live sign-in code per
    user. It goes through the same sender every code goes through, so the wait
    between two codes and the limits on how many are sent hold for it too:
    asked too soon, it sends nothing and says how long to wait, and the code
    sent before stays the live one. So it does when the mailer cannot send the
    email.

    The page showing the form reads, from here too, how long until a code may
    be sent again — the sender's own answer — and where the code went — the
    address masked, since the sign-in asking has proven a password and
    nothing more. Public: an application writing its own route sends a code
    again through it.
    """

    __slots__ = ("_code_generator", "_email_credential_repository")

    def __init__(
        self,
        email_credential_repository: EmailCredentialRepositoryInterface,
        code_generator: CodeGeneratorInterface,
    ) -> None:
        """Send codes again through ``code_generator``, to the addresses kept here.

        Args:
            email_credential_repository: Where the users' confirmed addresses
                are read.
            code_generator: Sends the fresh code, and tells how long until one
                may be.
        """
        self._email_credential_repository = email_credential_repository
        self._code_generator = code_generator

    @override
    def __repr__(self) -> str:
        """Name the type; what it holds says nothing a reader needs."""
        return f"{type(self).__name__}()"

    async def resend(self, user: UserInterface, realm: str) -> EmailResendResult:
        """Send ``user`` a fresh sign-in code at their confirmed address in ``realm``.

        Raises:
            InvalidConfigurationError: When ``email.secret`` or
                ``email.sender`` is missing or unusable.
        """
        credential = await confirmed_credential(
            self._email_credential_repository,
            realm,
            user.get_user_identifier(),
        )
        return await resend_result_of(self._code_generator, user, credential, _SIGN_IN)

    async def available_in(self, user: UserInterface, realm: str) -> int:
        """Return how many seconds must pass before a code may be sent again; ``0`` for none.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is missing or
                unusable.
        """
        credential = await confirmed_credential(
            self._email_credential_repository,
            realm,
            user.get_user_identifier(),
        )
        if credential is None:
            return 0
        return await self._code_generator.available_in(credential, _SIGN_IN)

    async def masked_recipient(self, user: UserInterface, realm: str) -> str | None:
        """Return the confirmed address of ``user`` in ``realm``, masked; ``None`` without one."""
        credential = await confirmed_credential(
            self._email_credential_repository,
            realm,
            user.get_user_identifier(),
        )
        return None if credential is None else masked_recipient(credential.get_recipient())
