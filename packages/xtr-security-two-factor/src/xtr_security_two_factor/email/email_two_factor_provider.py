"""The second step's provider of codes sent by email."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar, Final, final, override

from xtr_clock import SystemClock
from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_two_factor.exception.reused_two_factor_code_error import (
    ReusedTwoFactorCodeError,
)
from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface
    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    from .code_generator_interface import CodeGeneratorInterface
    from .email_code_hasher import EmailCodeHasher

__all__ = ["EmailTwoFactorProvider"]

_SEPARATORS: Final = re.compile(r"[\s-]+")
"""What a user may type between the digits of a code: dashes and any kind of space."""

_SIGN_IN: Final = EmailAuthCodePurpose.SIGN_IN
"""The purpose of every code this provider sends and checks."""


@final
class EmailTwoFactorProvider(TwoFactorProviderInterface):
    """Asks a user who confirmed an email address for a code sent to it.

    Registered as ``email`` (:attr:`ALIAS`); a proof of it is recorded as
    ``otp``, as a code from an app is, so the token cannot tell the two apart.
    Only a confirmed address starts a second step. Something is sent before a
    code can be checked, so it needs preparation: preparing sends a sign-in
    code to the confirmed address — or nothing, when the last one went out too
    recently or a limit refuses another, which never fails the sign-in: the
    code sent before keeps working.

    A code is checked against the live sign-in code — unspent, not ended,
    sent to the address confirmed now, so a code sent to an address replaced
    since proves nothing — by its keyed hash. A wrong code is counted against
    the live one, which the last wrong try allowed spends; a right one is
    spent in one step only one sign-in can win, and refused afterwards with
    :class:`~xtr_security_two_factor.exception.reused_two_factor_code_error.ReusedTwoFactorCodeError`.
    Every other refusal — no code sent, one ended or spent — is the plain
    wrong code, so the answer tells nobody guessing which it was.

    The code that wins records the use on the address it was sent to, by
    that address alone: an address confirmed in its place while the code was
    checked stays the user's.
    """

    ALIAS: ClassVar[str] = "email"
    """The name a pending token waits on this provider by."""

    __slots__ = (
        "_clock",
        "_code_generator",
        "_email_auth_code_repository",
        "_email_code_hasher",
        "_email_credential_repository",
        "_max_attempts",
    )

    def __init__(  # noqa: PLR0913 -- the stores, the hasher, the sender, the tries allowed and the clock
        self,
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        code_generator: CodeGeneratorInterface,
        *,
        max_attempts: int = 5,
        clock: ClockInterface | None = None,
    ) -> None:
        """Read addresses and codes, check and send codes through these.

        Args:
            email_credential_repository: Where the users' addresses are read.
            email_auth_code_repository: Where the codes sent are read, counted
                and spent.
            email_code_hasher: Tells a typed code from the hash kept of it.
            code_generator: Sends a sign-in code.
            max_attempts: How many wrong codes a code takes before it is
                spent.
            clock: The reader of the instant a code is checked at; the system
                clock when left out.
        """
        self._email_credential_repository = email_credential_repository
        self._email_auth_code_repository = email_auth_code_repository
        self._email_code_hasher = email_code_hasher
        self._code_generator = code_generator
        self._max_attempts = max_attempts
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and the wrong tries a code takes."""
        return f"{type(self).__name__}(max_attempts={self._max_attempts})"

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        """Tell whether the user confirmed an address in the context's realm."""
        credential = await self._confirmed(
            context.get_realm(),
            context.get_user().get_user_identifier(),
        )
        return credential is not None

    @override
    def needs_preparation(self) -> bool:
        """Answer that a code is sent before one can be checked."""
        return True

    @override
    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        """Send ``user`` a sign-in code at their confirmed address, unless it is too soon.

        Raises:
            InvalidConfigurationError: When ``email.secret`` or
                ``email.sender`` is missing or unusable.
        """
        credential = await self._confirmed(realm, user.get_user_identifier())
        if credential is None:
            return
        # A wait is answered by sending nothing: the code sent before keeps
        # working, and the sign-in is never failed for it.
        _ = await self._code_generator.generate_and_send(user, credential, _SIGN_IN)

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        """Tell whether ``authentication_code`` is the live sign-in code, and spend it when it is.

        Raises:
            ReusedTwoFactorCodeError: When a sign-in submitting the same code
                spent it a moment before.
            InvalidConfigurationError: When ``email.secret`` is missing or
                unusable.
        """
        user_identifier = user.get_user_identifier()
        credential = await self._confirmed(realm, user_identifier)
        if credential is None:
            return False
        now = self._clock.now()
        live = await self._email_auth_code_repository.find_active(
            realm,
            user_identifier,
            _SIGN_IN,
            now,
        )
        if live is None or live.get_credential_identifier() != credential.get_identifier():
            return False
        if not self._email_code_hasher.verify(
            live.get_code_hash(),
            _SEPARATORS.sub("", authentication_code),
            purpose=_SIGN_IN,
            realm=realm,
            user_identifier=user_identifier,
            identifier=live.get_identifier(),
        ):
            _ = await self._email_auth_code_repository.record_failure(
                live,
                self._max_attempts,
                now,
            )
            return False
        if not await self._email_auth_code_repository.spend(live, now):
            raise ReusedTwoFactorCodeError(
                "The emailed code was accepted before: a sign-in spent it a moment ago.",
            )
        await self._email_credential_repository.mark_used(credential, now)
        return True

    @override
    def get_authentication_method(self) -> str:
        """Return ``otp``: an emailed code is a one-time password."""
        return AuthenticationMethod.ONE_TIME_PASSWORD

    async def _confirmed(self, realm: str, user_identifier: str) -> EmailCredentialInterface | None:
        """Return the user's address in ``realm`` when it is confirmed, ``None`` otherwise."""
        credential = await self._email_credential_repository.find(realm, user_identifier)

        return credential if credential is not None and credential.is_confirmed() else None
