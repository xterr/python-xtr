"""The second step's provider of codes from an authenticator app."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, final, override

from xtr_clock import SystemClock
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.exception import AuthenticationServiceError

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.exception.reused_two_factor_code_error import (
    ReusedTwoFactorCodeError,
)
from xtr_security_two_factor.exception.secret_decryption_error import SecretDecryptionError
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)

from ._secret_binding import secret_binding
from .totp_configuration import TotpConfiguration

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.encryption.secret_encrypter_interface import (
        SecretEncrypterInterface,
    )
    from xtr_security_two_factor.model.totp_credential_interface import TotpCredentialInterface
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )

    from .totp_authenticator_interface import TotpAuthenticatorInterface

__all__ = ["TotpAuthenticatorTwoFactorProvider"]


@final
class TotpAuthenticatorTwoFactorProvider(TwoFactorProviderInterface):
    """Asks a user who enrolled an authenticator app for a code of it.

    Registered as ``totp`` (:attr:`ALIAS`); a proof of it is recorded as
    ``otp``. Only a confirmed enrolment starts a second step. Nothing is sent
    before the form is shown — the app shows the code — so it needs no
    preparation.

    A right code is spent: its time step is claimed in the store, in one step
    only one sign-in can win, and a code of that step or an earlier one is
    refused afterwards with
    :class:`~xtr_security_two_factor.exception.reused_two_factor_code_error.ReusedTwoFactorCodeError`
    — so a code seen over a shoulder cannot be used again before it expires.

    A stored secret that cannot be read — altered, written under a key no
    longer configured — fails the sign-in with the family's
    :class:`~xtr_security_core.exception.AuthenticationServiceError`: the code
    could not be weighed at all, and the login is refused as any failed one is
    rather than ending as a server error.
    """

    ALIAS: ClassVar[str] = "totp"
    """The name a pending token waits on this provider by."""

    __slots__ = (
        "_clock",
        "_secret_encrypter",
        "_totp_authenticator",
        "_totp_credential_repository",
    )

    def __init__(
        self,
        totp_credential_repository: TotpCredentialRepositoryInterface,
        secret_encrypter: SecretEncrypterInterface,
        totp_authenticator: TotpAuthenticatorInterface,
        clock: ClockInterface | None = None,
    ) -> None:
        """Read enrolments, decrypt their secrets and check codes through these.

        Args:
            totp_credential_repository: Where the enrolments are read, and a
                code's time step claimed.
            secret_encrypter: Reads an enrolment's secret back.
            totp_authenticator: Checks a code against the secret.
            clock: The reader of the instant a code is recorded spent at.
                Defaults to the system clock.
        """
        self._totp_credential_repository = totp_credential_repository
        self._secret_encrypter = secret_encrypter
        self._totp_authenticator = totp_authenticator
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        """Tell whether the user enrolled an app in the context's realm, and confirmed it."""
        credential = await self._confirmed(
            context.get_realm(),
            context.get_user().get_user_identifier(),
        )
        return credential is not None

    @override
    def needs_preparation(self) -> bool:
        """Answer that nothing is sent: the app shows the code."""
        return False

    @override
    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        """Send nothing: the app shows the code."""
        del user, realm

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        """Tell whether ``authentication_code`` is the app's, and spend it when it is.

        Raises:
            ReusedTwoFactorCodeError: When the code is of a time step a code
                was accepted in already, or a later one — including one a
                sign-in submitting the same code claimed a moment before.
            AuthenticationServiceError: When the stored secret cannot be read.
        """
        credential = await self._confirmed(realm, user.get_user_identifier())
        if credential is None:
            return False
        time_step = self._totp_authenticator.check_code(
            self._configuration_of(credential),
            authentication_code,
        )
        if time_step is None:
            return False
        if credential.is_time_step_used(time_step) or not (
            await self._totp_credential_repository.claim_time_step(
                credential,
                time_step,
                self._clock.now(),
            )
        ):
            raise ReusedTwoFactorCodeError(
                "The authenticator app's code was accepted before: its time step is spent.",
            )

        return True

    @override
    def get_authentication_method(self) -> str:
        """Return ``otp``: a code from an app is a one-time password."""
        return AuthenticationMethod.ONE_TIME_PASSWORD

    async def _confirmed(self, realm: str, user_identifier: str) -> TotpCredentialInterface | None:
        """Return the user's enrolment in ``realm`` when it is confirmed, ``None`` otherwise."""
        credential = await self._totp_credential_repository.find(realm, user_identifier)

        return credential if credential is not None and credential.is_confirmed() else None

    def _configuration_of(self, credential: TotpCredentialInterface) -> TotpConfiguration:
        """Return the secret and the shape of ``credential``'s codes.

        Raises:
            AuthenticationServiceError: When the secret does not decrypt, or
                the stored shape is not one an app computes codes in.
        """
        try:
            return TotpConfiguration(
                self._secret_encrypter.decrypt(
                    credential.get_secret(),
                    associated_data=secret_binding(credential.get_identifier()),
                ),
                credential.get_algorithm(),
                credential.get_digits(),
                credential.get_period(),
            )
        except (SecretDecryptionError, InvalidArgumentError) as error:
            raise AuthenticationServiceError(
                "The authenticator app's stored secret cannot be read, so its code cannot be "
                "checked.",
            ) from error
