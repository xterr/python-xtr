"""Beginning an authenticator-app enrolment, and confirming it with a first code."""

from __future__ import annotations

import base64
import secrets
from datetime import timedelta
from typing import TYPE_CHECKING, final

from xtr_clock import SystemClock
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from xtr_security_two_factor.model.totp_credential import TotpCredential

from ._secret_binding import secret_binding
from .provisioning_uri import provisioning_uri
from .totp_account_name_interface import TotpAccountNameInterface
from .totp_authenticator_two_factor_provider import TotpAuthenticatorTwoFactorProvider
from .totp_configuration import TotpConfiguration
from .totp_enrollment_state import TotpEnrollmentState

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.encryption.secret_encrypter_interface import (
        SecretEncrypterInterface,
    )
    from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )

    from .totp_authenticator_interface import TotpAuthenticatorInterface

__all__ = ["TotpEnrollment"]

_KIND = TotpAuthenticatorTwoFactorProvider.ALIAS
"""The factor this enrols, as a change of it is announced."""


@final
class TotpEnrollment:
    """Enrols a user's authenticator app: a secret first, then a code proving the app holds it.

    :meth:`begin` draws a new secret, stores it encrypted as the enrolment the
    user began in the realm — replacing one begun before and never confirmed,
    never the app confirmed — and hands back the URI and the secret to show,
    once. :meth:`confirm` takes the first code the new app shows: right, the
    enrolment is confirmed, it replaces the app confirmed before, and from the
    next sign-in on the user is asked for its code. An enrolment begun starts
    no second step, so a user who never finished enrolling is not locked out
    by an app they never set up. Only an enrolment begun is confirmed: with
    none begun, a code is weighed against nothing, and no time step of the
    app the user signs in with is spent outside a sign-in.

    Beginning again leaves the app the user had asked for at every sign-in
    until the new one is confirmed: an enrolment abandoned halfway never
    switches the second factor off. Put the routes beginning and confirming an
    enrolment behind a recent sign-in (``IS_AUTHENTICATED_FULLY`` at least, a
    fresh password where it matters): confirming one replaces the app.

    The code confirming an enrolment is spent like any other: its time step is
    claimed, so it cannot sign anyone in afterwards.

    :meth:`remove` forgets the app, confirmed or begun. An app confirmed or
    forgotten is announced on the family's
    :class:`~xtr_security_http.event.FactorChangedEvent` once stored, so a
    route, a console command and an application's own page announce it
    alike. :meth:`pending_state`
    reads the secret of an enrolment begun back, for a page showing it again
    a little while after it began — to the user, on a recent sign-in, and
    never through the session.

    The app shows the enrolment under the user's identifier, or under the
    account a user class implementing
    :class:`~xtr_security_two_factor.totp.totp_account_name_interface.TotpAccountNameInterface`
    names — an email address rather than an opaque number. Only that label
    changes: the enrolment is stored, and looked up, under the identifier.
    """

    __slots__ = (
        "_algorithm",
        "_clock",
        "_credential_class",
        "_digits",
        "_event_dispatcher",
        "_issuer",
        "_period",
        "_secret_encrypter",
        "_server_name",
        "_totp_authenticator",
        "_totp_credential_repository",
    )

    def __init__(  # noqa: PLR0913 -- one parameter per collaborator and per part of the codes' shape
        self,
        totp_credential_repository: TotpCredentialRepositoryInterface,
        secret_encrypter: SecretEncrypterInterface,
        totp_authenticator: TotpAuthenticatorInterface,
        event_dispatcher: EventDispatcherInterface,
        *,
        issuer: str | None = None,
        server_name: str | None = None,
        algorithm: str = "sha1",
        digits: int = 6,
        period: int = 30,
        credential_class: type[AbstractTotpCredential] = TotpCredential,
        clock: ClockInterface | None = None,
    ) -> None:
        """Enrol through these collaborators, codes of this shape, enrolments of this class.

        Args:
            totp_credential_repository: Where the enrolment is stored.
            secret_encrypter: Encrypts the secret before it is stored, and
                reads it back to check the confirming code.
            totp_authenticator: Draws the secret and checks the code.
            event_dispatcher: Where an app confirmed or forgotten is
                announced.
            issuer: The application's name, as the app shows it.
            server_name: Written after the account in the app's label.
            algorithm: The hash the codes are computed with.
            digits: How many digits a code has.
            period: How many seconds a code lasts.
            credential_class: The class an enrolment is created as.
            clock: The reader of the current instant. Defaults to the system
                clock.
        """
        self._totp_credential_repository = totp_credential_repository
        self._secret_encrypter = secret_encrypter
        self._totp_authenticator = totp_authenticator
        self._event_dispatcher = event_dispatcher
        self._issuer = issuer
        self._server_name = server_name
        self._algorithm = algorithm
        self._digits = digits
        self._period = period
        self._credential_class = credential_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def begin(self, user: UserInterface, *, realm: str = "default") -> TotpEnrollmentState:
        """Store a new enrolment ``user`` begins in ``realm``, and return what to show.

        The app the user confirmed before, if any, stays the one a sign-in
        asks a code of until this one is confirmed. The URI labels the app's
        account with the name the user gives, if any; the enrolment is stored
        under the user's identifier either way.

        Raises:
            InvalidArgumentError: When the codes' shape is not one an app
                computes, or the account name or the issuer holds a colon.
            InvalidConfigurationError: When no key to encrypt the secret with
                is configured.
        """
        secret = self._totp_authenticator.generate_secret()
        configuration = TotpConfiguration(secret, self._algorithm, self._digits, self._period)
        uri = provisioning_uri(
            configuration,
            _account_label(user),
            issuer=self._issuer,
            server_name=self._server_name,
        )
        identifier = secrets.token_hex(16)
        credential = self._credential_class(
            identifier,
            realm,
            user.get_user_identifier(),
            secret=self._secret_encrypter.encrypt(
                secret,
                associated_data=secret_binding(identifier),
            ),
            created_at=self._clock.now(),
            algorithm=self._algorithm,
            digits=self._digits,
            period=self._period,
        )
        await self._totp_credential_repository.save(credential)

        return TotpEnrollmentState(
            provisioning_uri=uri,
            secret=base64.b32encode(secret).decode("ascii").rstrip("="),
        )

    async def confirm(self, user: UserInterface, code: str, *, realm: str = "default") -> bool:
        """Confirm the enrolment of ``user`` in ``realm`` with ``code``, and say whether it did.

        The code is weighed against the enrolment the user began — the app
        confirmed before has no say in it — and, confirmed, that enrolment
        replaces the app confirmed before. A code that is wrong, or of a time
        step already spent, confirms nothing; neither does a code for a user
        who began no enrolment — not even one of the app already confirmed,
        which is weighed against nothing and spends none of its time steps:
        only a sign-in does. Only an app confirmed is announced.

        Raises:
            SecretDecryptionError: When the stored secret does not decrypt.
        """
        credential = await self._totp_credential_repository.find_pending(
            realm,
            user.get_user_identifier(),
        )
        if credential is None:
            return False
        configuration = TotpConfiguration(
            self._secret_encrypter.decrypt(
                credential.get_secret(),
                associated_data=secret_binding(credential.get_identifier()),
            ),
            credential.get_algorithm(),
            credential.get_digits(),
            credential.get_period(),
        )
        time_step = self._totp_authenticator.check_code(
            configuration,
            code,
            credential.get_last_used_time_step(),
        )
        now = self._clock.now()
        if time_step is None or not await self._totp_credential_repository.claim_time_step(
            credential,
            time_step,
            now,
        ):
            return False
        _ = credential.confirm(now)
        await self._totp_credential_repository.save(credential)
        _ = await self._event_dispatcher.dispatch(
            FactorChangedEvent(user, realm, _KIND, "enrolled"),
        )

        return True

    async def remove(self, user: UserInterface, *, realm: str = "default") -> bool:
        """Forget the app ``user`` enrolled in ``realm``, confirmed or begun; say whether one was.

        From the next sign-in on, the user is asked for no code of an app.
        A browser trusted under the factors the app was part of is retired with
        it: the generation it was bound to no longer stands. Forgetting one is
        announced; finding none, nothing is.
        """
        user_identifier = user.get_user_identifier()
        removed = False
        for credential in (
            await self._totp_credential_repository.find_pending(realm, user_identifier),
            await self._totp_credential_repository.find(realm, user_identifier),
        ):
            if credential is not None:
                await self._totp_credential_repository.remove(credential)
                removed = True
        if removed:
            _ = await self._event_dispatcher.dispatch(
                FactorChangedEvent(user, realm, _KIND, "removed"),
            )
        return removed

    async def pending_state(
        self,
        user: UserInterface,
        *,
        realm: str = "default",
        max_age: int,
    ) -> TotpEnrollmentState | None:
        """Return what to show of the enrolment ``user`` began, while younger than ``max_age``.

        A page rendered after the enrolment began shows its URI and secret
        again for that long, so a form that posted the beginning lands on a
        page that can show them without the secret ever entering the session.
        Older, or with none begun, nothing is shown: the user begins again.
        The enrolment is looked up under the user's identifier, and its URI
        labelled as :meth:`begin` labels it.

        Raises:
            SecretDecryptionError: When the stored secret does not decrypt.
            InvalidConfigurationError: When no key to decrypt it with is
                configured.
        """
        credential = await self._totp_credential_repository.find_pending(
            realm,
            user.get_user_identifier(),
        )
        if credential is None:
            return None
        if self._clock.now() >= credential.get_created_at() + timedelta(seconds=max_age):
            return None
        secret = self._secret_encrypter.decrypt(
            credential.get_secret(),
            associated_data=secret_binding(credential.get_identifier()),
        )
        configuration = TotpConfiguration(
            secret,
            credential.get_algorithm(),
            credential.get_digits(),
            credential.get_period(),
        )
        return TotpEnrollmentState(
            provisioning_uri=provisioning_uri(
                configuration,
                _account_label(user),
                issuer=self._issuer,
                server_name=self._server_name,
            ),
            secret=base64.b32encode(secret).decode("ascii").rstrip("="),
        )


def _account_label(user: UserInterface) -> str:
    """Return the account ``user``'s app shows: the name it gives, else its identifier."""
    if isinstance(user, TotpAccountNameInterface):
        name = user.get_totp_account_name().strip()
        if name:
            return name
    return user.get_user_identifier()
