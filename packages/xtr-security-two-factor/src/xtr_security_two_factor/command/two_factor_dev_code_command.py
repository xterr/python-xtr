"""``two-factor:dev:code``: print the code a user's authenticator app shows now, in development."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final, final

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.twofactor.totp import TOTP

# SystemClock is read at runtime, so the clock's interface rides the same
# import rather than a typing-only one.
from xtr_clock import ClockInterface, SystemClock
from xtr_console import Argument, ConsoleStyle, ExitCode, Option, as_command, escape
from xtr_dependency_injection import (  # noqa: TC002 — container hydrates this constructor at runtime
    KernelInterface,
)

from xtr_security_two_factor.encryption.secret_encrypter_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    SecretEncrypterInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (  # noqa: TC001 — container hydrates this constructor at runtime
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.totp import secret_binding

from ._registry import TWO_FACTOR_COMMANDS

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from cryptography.hazmat.primitives.twofactor.hotp import HOTPHashTypes

__all__ = ["TwoFactorDevCodeCommand"]

#: The one environment the command answers in.
_DEV: Final = "dev"

_HASHES: Final[Mapping[str, Callable[[], HOTPHashTypes]]] = {
    "sha1": hashes.SHA1,
    "sha256": hashes.SHA256,
    "sha512": hashes.SHA512,
}


@as_command("two-factor:dev:code", registry=TWO_FACTOR_COMMANDS)
@final
class TwoFactorDevCodeCommand:
    """Prints the code a user's authenticator app shows right now — in development only.

    A developer signing in as a seeded user has no phone holding that user's
    app: this reads the enrolment's secret and computes the code the app
    would show, so a begun enrolment can be confirmed, or a real sign-in
    finished, without one. ``--pending`` reads the enrolment begun and not
    confirmed yet — the one confirming an enrolment asks a code of — rather
    than the app a sign-in asks for.

    It is gated twice: the bundle registers it only in the ``dev``
    environment, and it refuses to run in any other before reading anything.
    Only the code and how long it lasts are printed, never the secret.
    """

    __slots__ = ("_clock", "_kernel", "_secret_encrypter", "_totp_credential_repository")

    def __init__(
        self,
        totp_credential_repository: TotpCredentialRepositoryInterface,
        secret_encrypter: SecretEncrypterInterface,
        kernel: KernelInterface,
        clock: ClockInterface | None = None,
    ) -> None:
        """Read enrolments through these collaborators, in the environment ``kernel`` runs.

        Args:
            totp_credential_repository: Where the enrolments are kept.
            secret_encrypter: Reads an enrolment's secret back.
            kernel: Tells the environment the command runs in.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._totp_credential_repository = totp_credential_repository
        self._secret_encrypter = secret_encrypter
        self._kernel = kernel
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def __call__(
        self,
        io: ConsoleStyle,
        user: Annotated[str, Argument(help="The identifier of the user whose code to print.")],
        *,
        realm: Annotated[
            str,
            Option(help="The realm the user's second factors are kept under."),
        ] = "default",
        pending: Annotated[
            bool,
            Option(
                name="--pending",
                help="Read the enrolment begun and not confirmed yet, not the confirmed app.",
            ),
        ] = False,
    ) -> int:
        """Print the code a user's authenticator app shows now, and how long it lasts."""
        if self._kernel.environment != _DEV:
            io.error(f'two-factor:dev:code runs only in the "{_DEV}" environment.')
            return ExitCode.FAILURE
        standing = "begun" if pending else "confirmed"
        repository = self._totp_credential_repository
        credential = await (
            repository.find_pending(realm, user) if pending else repository.find(realm, user)
        )
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        if credential is None:
            io.error(f"No {standing} authenticator app of {whose}.")
            return ExitCode.FAILURE
        secret = self._secret_encrypter.decrypt(
            credential.get_secret(),
            associated_data=secret_binding(credential.get_identifier()),
        )
        period = credential.get_period()
        totp = TOTP(
            secret,
            credential.get_digits(),
            _HASHES[credential.get_algorithm()](),
            period,
        )
        now = int(self._clock.now().timestamp())
        code = totp.generate(now).decode("ascii")
        io.success(
            f"The {standing} authenticator app of {whose} shows {code}, "
            f"for {period - now % period} more seconds.",
        )

        return ExitCode.SUCCESS
