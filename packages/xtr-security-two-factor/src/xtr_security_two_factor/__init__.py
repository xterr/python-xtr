"""A second sign-in step for xtr security, after the first factor.

A user who enrolled a second factor signs in in two steps. The first factor — a
password, an OpenID Connect login — leaves a pending token that can do nothing
but finish the second step or abandon it, and a code from an authenticator app,
a backup code or a trusted device finishes it.

:class:`TwoFactorToken` is that pending token, created by a
:class:`TwoFactorTokenFactoryInterface`; :class:`PendingTokenRefreshListener`
keeps it signed in while the firewall reloads its user between the steps. The
events the step announces are re-exported here, with
:class:`TwoFactorAuthenticationEvents`, the names they are dispatched under;
the errors live in :mod:`xtr_security_two_factor.exception`.

On a firewall's own dispatcher, :class:`AuthenticationTokenListener` puts the
pending token in place of the token a first factor's login created,
:class:`AuthenticationSuccessEventSuppressor` keeps that login from being
announced as a finished sign-in, and :class:`SuppressRememberMeListener` holds
its remember-me cookie back until the second step is done — the marks those
steps leave on a token are named by :class:`TwoFactorTokenAttributes`.

The code form is submitted to :class:`TwoFactorAuthenticator`, whose passport
carries the code as :class:`TwoFactorCodeCredentials`;
:class:`CheckTwoFactorCodeListener` proves it with the provider asked for now,
once :class:`TwoFactorThrottlingListener` counted it under the account's limit.
A finished sign-in, a code that failed and a code still owed are answered by
:class:`DefaultAuthenticationSuccessHandler`,
:class:`DefaultAuthenticationFailureHandler` and
:class:`DefaultAuthenticationRequiredHandler` — the last an
:class:`AuthenticationRequiredHandlerInterface` — or, for a client speaking
JSON, by :class:`JsonAuthenticationSuccessHandler`,
:class:`JsonAuthenticationFailureHandler` and
:class:`JsonAuthenticationRequiredHandler`. A firewall's configuration lives in
:mod:`xtr_security_two_factor.bundle`, beside the bundle wiring the step into an
application, and the factory wiring a firewall's step in
:mod:`xtr_security_two_factor.factory`.

A provider is one way of proving the second factor
(:class:`TwoFactorProviderInterface`), declared with
:func:`as_two_factor_provider` and found by name in a
:class:`TwoFactorProviderRegistry`. When a first factor succeeds,
:class:`TwoFactorProviderInitiator` asks each provider, through the
:class:`AuthenticationContextInterface` of that first factor, whether the user
has its factor, and holds the first factor's token back in a pending one when
some have.

Before that, each :class:`TwoFactorConditionInterface` a
:class:`TwoFactorConditionRegistry` holds may keep the step from starting —
:class:`AuthenticatedTokenCondition`, :class:`IpWhitelistCondition`,
:class:`MultiFactorProofCondition`, :class:`TrustedDeviceCondition` — and a
step kept from starting is announced.

While the step is pending, :class:`TwoFactorAuthenticationTrustResolver` tells
every reader of the trust resolver that the sign-in is not finished,
:class:`TwoFactorInProgressVoter` grants the step's own paths, and
:class:`TwoFactorAccessDecider` tells which paths it may reach at all: the
step's own, those open to anyone, and the firewall's logout.

In the firewall's chain, :class:`TwoFactorAccessListener` holds a pending
sign-in to those paths, sending it to its code form from any other, and
:class:`TwoFactorExceptionListener`, built per call by
:func:`answer_denied_pending_sign_in`, answers an access a route denies it with
that form too. :class:`TwoFactorProviderPreparationListener` hears the moments
that ask for a provider to be prepared:
:func:`prepare_two_factor_provider_for_the_form` prepares it as the code form is
announced, before the page renders, and :func:`prepare_two_factor_provider` as
the response is decided for every other moment. The page rendering the form takes a
:class:`TwoFactorFormContext` through the :class:`TwoFactorForm` route marker.

What the second step keeps about a user's factors are its stored models — an
authenticator-app enrolment (:class:`TotpCredentialInterface`), a backup code
(:class:`BackupCodeInterface`), a trusted browser (:class:`TrustedDeviceInterface`),
an email address codes are sent to (:class:`EmailCredentialInterface`) and a
code sent there (:class:`EmailAuthCodeInterface`, sent for an
:class:`EmailAuthCodePurpose`), each with its abstract base and its shipped
class — read and written through one repository each
(:class:`TotpCredentialRepositoryInterface`, :class:`BackupCodeRepositoryInterface`,
:class:`TrustedDeviceRepositoryInterface`, :class:`EmailCredentialRepositoryInterface`,
:class:`EmailAuthCodeRepositoryInterface`).
:class:`CredentialsRevoker` forgets every factor of a user at once
(:class:`CredentialsRevokerInterface`).

An authenticator app's secret is stored encrypted by a
:class:`SecretEncrypterInterface` — :class:`AesGcmSecretEncrypter`, under keys
the application supplies — bound to its enrolment by :func:`secret_binding`.

Codes from an authenticator app are checked by a :class:`TotpAuthenticator`
(:class:`TotpAuthenticatorInterface`) for the :class:`TotpConfiguration` of an
enrolment, which :class:`TotpEnrollment` begins — handing the
:class:`TotpEnrollmentState` to show back once, labelled with the account a
user implementing :class:`TotpAccountNameInterface` names — and confirms;
:class:`TotpAuthenticatorTwoFactorProvider` is their provider, ``totp``, and
:mod:`xtr_security_two_factor.totp` writes the ``otpauth://`` URI.

Backup codes are issued, checked and spent by a :class:`BackupCodeManager`
(:class:`BackupCodeManagerInterface`), and accepted in place of a provider's
code by :class:`CheckBackupCodeListener`.

Codes sent by email are asked for by :class:`EmailTwoFactorProvider`, ``email``:
a :class:`CodeGenerator` (:class:`CodeGeneratorInterface`) makes each, keeps it
as the keyed hash an :class:`EmailCodeHasher` makes, counts it under the limits
an :class:`EmailSendLimiter` keeps, hands it to an
:class:`AuthCodeMailerInterface` and announces it with an
:class:`EmailCodeSentEvent`. :class:`EmailCodeResender` sends a pending sign-in's
code again on the user's asking, answering with an :class:`EmailResendResult`;
the code page offers it through the :class:`EmailResendForm` route marker,
which injects an :class:`EmailResendContext`. The step's own routes live in
:mod:`xtr_security_two_factor.routing`, their controllers in
:mod:`xtr_security_two_factor.controller`.

A signed-in user manages their factors through the enrolment routes, or an
application's own pages over :class:`TotpEnrollment`, :class:`EmailEnrollment`
and :class:`BackupCodeManagerInterface`; the enrolment page reads a
:class:`TwoFactorEnrollmentContext` — the user's
:class:`TwoFactorEnrollmentStatus` among it — through the
:class:`TwoFactorEnrollmentForm` route marker. The services storing a change —
the enrolment services, the backup-code manager, the trusted-browser manager,
the revoker — announce it on the security family's ``FactorChangedEvent``, so a
route, a console command and an application's own page announce it alike;
:class:`FactorChangeNoticeListener` tells the user's address of it, whichever
package announced the change. The enrolment routes add a
:class:`TwoFactorEnrolledEvent` or a :class:`TwoFactorRemovedEvent` of their
own.

A browser the user trusted skips the second step: a
:class:`TrustedDeviceManager` (:class:`TrustedDeviceManagerInterface`) trusts it
on a server-side record bound to the user's :class:`FactorGeneration` and
tells it apart by a rotating cookie, :class:`TrustedDeviceCookie`, which
:class:`TrustedDeviceCookieListener` writes onto the response. The code form
asks for the trust with a :class:`TrustedDeviceBadge`, which
:class:`TrustedDeviceListener` honours once the step is finished.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .authentication import (
    AuthenticationRequiredHandlerInterface,
    DefaultAuthenticationFailureHandler,
    DefaultAuthenticationRequiredHandler,
    DefaultAuthenticationSuccessHandler,
    JsonAuthenticationFailureHandler,
    JsonAuthenticationRequiredHandler,
    JsonAuthenticationSuccessHandler,
)
from .authentication.token import (
    TwoFactorToken,
    TwoFactorTokenAttributes,
    TwoFactorTokenFactory,
    TwoFactorTokenFactoryInterface,
    TwoFactorTokenInterface,
)
from .authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from .authentication_context import AuthenticationContext
from .authentication_context_factory import AuthenticationContextFactory
from .authentication_context_factory_interface import AuthenticationContextFactoryInterface
from .authentication_context_interface import AuthenticationContextInterface
from .authenticator import TrustedDeviceBadge, TwoFactorAuthenticator, TwoFactorCodeCredentials
from .authorization import TwoFactorAccessDecider, TwoFactorInProgressVoter
from .backup_code import BackupCodeManager, BackupCodeManagerInterface
from .condition import (
    AuthenticatedTokenCondition,
    IpWhitelistCondition,
    MultiFactorProofCondition,
    TrustedDeviceCondition,
    TwoFactorConditionInterface,
    TwoFactorConditionRegistry,
)
from .decorator import (
    EmailResendContext,
    EmailResendForm,
    TwoFactorEnrollmentContext,
    TwoFactorEnrollmentForm,
    TwoFactorForm,
    TwoFactorFormContext,
    as_two_factor_provider,
    email_resend_context_of,
    two_factor_form_context_of,
)
from .email import (
    AuthCodeMailerInterface,
    CodeGenerator,
    CodeGeneratorInterface,
    EmailCodeHasher,
    EmailCodeResender,
    EmailEnrollment,
    EmailResendResult,
    EmailSendLimiter,
    EmailTwoFactorProvider,
)
from .encryption import AesGcmSecretEncrypter, SecretEncrypterInterface
from .enrollment import TwoFactorEnrollmentStatus
from .event import (
    BackupCodeConsumedEvent,
    EmailCodeSentEvent,
    TrustedDeviceAddedEvent,
    TrustedDeviceTheftEvent,
    TwoFactorAuthenticationAttemptEvent,
    TwoFactorAuthenticationCompleteEvent,
    TwoFactorAuthenticationEvent,
    TwoFactorAuthenticationFailureEvent,
    TwoFactorAuthenticationFormEvent,
    TwoFactorAuthenticationRequiredEvent,
    TwoFactorAuthenticationSkippedEvent,
    TwoFactorAuthenticationSuccessEvent,
    TwoFactorCodeCheckEvent,
    TwoFactorCodeEvent,
    TwoFactorCodeInvalidEvent,
    TwoFactorCodeReusedEvent,
    TwoFactorCodeValidEvent,
    TwoFactorEnrolledEvent,
    TwoFactorRemovedEvent,
)
from .event_listener import (
    AuthenticationSuccessEventSuppressor,
    AuthenticationTokenListener,
    CheckBackupCodeListener,
    CheckTwoFactorCodeListener,
    FactorChangeNoticeListener,
    PendingTokenRefreshListener,
    ReAuthenticationListener,
    SuppressRememberMeListener,
    TrustedDeviceListener,
    TwoFactorThrottlingListener,
)
from .firewall import (
    TwoFactorAccessListener,
    TwoFactorExceptionListener,
    answer_denied_pending_sign_in,
)
from .ip_whitelist import DefaultIpWhitelistProvider, IpWhitelistProviderInterface
from .model import (
    AbstractBackupCode,
    AbstractEmailAuthCode,
    AbstractEmailCredential,
    AbstractTotpCredential,
    AbstractTrustedDevice,
    BackupCode,
    BackupCodeInterface,
    EmailAuthCode,
    EmailAuthCodeInterface,
    EmailAuthCodePurpose,
    EmailCredential,
    EmailCredentialInterface,
    PreferredProviderInterface,
    TotpCredential,
    TotpCredentialInterface,
    TrustedDevice,
    TrustedDeviceInterface,
)
from .provider import (
    PreparationRecorderInterface,
    TokenPreparationRecorder,
    TwoFactorProviderDecider,
    TwoFactorProviderDeciderInterface,
    TwoFactorProviderInitiator,
    TwoFactorProviderInterface,
    TwoFactorProviderPreparationListener,
    TwoFactorProviderRegistry,
    prepare_two_factor_provider,
    prepare_two_factor_provider_for_the_form,
)
from .repository import (
    BackupCodeRepositoryInterface,
    EmailAuthCodeRepositoryInterface,
    EmailCredentialRepositoryInterface,
    TotpCredentialRepositoryInterface,
    TrustedDeviceRepositoryInterface,
)
from .service import CredentialsRevoker, CredentialsRevokerInterface
from .totp import (
    TotpAccountNameInterface,
    TotpAuthenticator,
    TotpAuthenticatorInterface,
    TotpAuthenticatorTwoFactorProvider,
    TotpConfiguration,
    TotpEnrollment,
    TotpEnrollmentState,
    secret_binding,
)
from .trusted_device import (
    FactorGeneration,
    TrustedDeviceCookie,
    TrustedDeviceCookieListener,
    TrustedDeviceManager,
    TrustedDeviceManagerInterface,
)
from .two_factor_authentication_events import TwoFactorAuthenticationEvents

__all__ = [
    "AbstractBackupCode",
    "AbstractEmailAuthCode",
    "AbstractEmailCredential",
    "AbstractTotpCredential",
    "AbstractTrustedDevice",
    "AesGcmSecretEncrypter",
    "AuthCodeMailerInterface",
    "AuthenticatedTokenCondition",
    "AuthenticationContext",
    "AuthenticationContextFactory",
    "AuthenticationContextFactoryInterface",
    "AuthenticationContextInterface",
    "AuthenticationRequiredHandlerInterface",
    "AuthenticationSuccessEventSuppressor",
    "AuthenticationTokenListener",
    "BackupCode",
    "BackupCodeConsumedEvent",
    "BackupCodeInterface",
    "BackupCodeManager",
    "BackupCodeManagerInterface",
    "BackupCodeRepositoryInterface",
    "CheckBackupCodeListener",
    "CheckTwoFactorCodeListener",
    "CodeGenerator",
    "CodeGeneratorInterface",
    "CredentialsRevoker",
    "CredentialsRevokerInterface",
    "DefaultAuthenticationFailureHandler",
    "DefaultAuthenticationRequiredHandler",
    "DefaultAuthenticationSuccessHandler",
    "DefaultIpWhitelistProvider",
    "EmailAuthCode",
    "EmailAuthCodeInterface",
    "EmailAuthCodePurpose",
    "EmailAuthCodeRepositoryInterface",
    "EmailCodeHasher",
    "EmailCodeResender",
    "EmailCodeSentEvent",
    "EmailCredential",
    "EmailCredentialInterface",
    "EmailCredentialRepositoryInterface",
    "EmailEnrollment",
    "EmailResendContext",
    "EmailResendForm",
    "EmailResendResult",
    "EmailSendLimiter",
    "EmailTwoFactorProvider",
    "FactorChangeNoticeListener",
    "FactorGeneration",
    "IpWhitelistCondition",
    "IpWhitelistProviderInterface",
    "JsonAuthenticationFailureHandler",
    "JsonAuthenticationRequiredHandler",
    "JsonAuthenticationSuccessHandler",
    "MultiFactorProofCondition",
    "PendingTokenRefreshListener",
    "PreferredProviderInterface",
    "PreparationRecorderInterface",
    "ReAuthenticationListener",
    "SecretEncrypterInterface",
    "SuppressRememberMeListener",
    "TokenPreparationRecorder",
    "TotpAccountNameInterface",
    "TotpAuthenticator",
    "TotpAuthenticatorInterface",
    "TotpAuthenticatorTwoFactorProvider",
    "TotpConfiguration",
    "TotpCredential",
    "TotpCredentialInterface",
    "TotpCredentialRepositoryInterface",
    "TotpEnrollment",
    "TotpEnrollmentState",
    "TrustedDevice",
    "TrustedDeviceAddedEvent",
    "TrustedDeviceBadge",
    "TrustedDeviceCondition",
    "TrustedDeviceCookie",
    "TrustedDeviceCookieListener",
    "TrustedDeviceInterface",
    "TrustedDeviceListener",
    "TrustedDeviceManager",
    "TrustedDeviceManagerInterface",
    "TrustedDeviceRepositoryInterface",
    "TrustedDeviceTheftEvent",
    "TwoFactorAccessDecider",
    "TwoFactorAccessListener",
    "TwoFactorAuthenticationAttemptEvent",
    "TwoFactorAuthenticationCompleteEvent",
    "TwoFactorAuthenticationEvent",
    "TwoFactorAuthenticationEvents",
    "TwoFactorAuthenticationFailureEvent",
    "TwoFactorAuthenticationFormEvent",
    "TwoFactorAuthenticationRequiredEvent",
    "TwoFactorAuthenticationSkippedEvent",
    "TwoFactorAuthenticationSuccessEvent",
    "TwoFactorAuthenticationTrustResolver",
    "TwoFactorAuthenticator",
    "TwoFactorCodeCheckEvent",
    "TwoFactorCodeCredentials",
    "TwoFactorCodeEvent",
    "TwoFactorCodeInvalidEvent",
    "TwoFactorCodeReusedEvent",
    "TwoFactorCodeValidEvent",
    "TwoFactorConditionInterface",
    "TwoFactorConditionRegistry",
    "TwoFactorEnrolledEvent",
    "TwoFactorEnrollmentContext",
    "TwoFactorEnrollmentForm",
    "TwoFactorEnrollmentStatus",
    "TwoFactorExceptionListener",
    "TwoFactorForm",
    "TwoFactorFormContext",
    "TwoFactorInProgressVoter",
    "TwoFactorProviderDecider",
    "TwoFactorProviderDeciderInterface",
    "TwoFactorProviderInitiator",
    "TwoFactorProviderInterface",
    "TwoFactorProviderPreparationListener",
    "TwoFactorProviderRegistry",
    "TwoFactorRemovedEvent",
    "TwoFactorThrottlingListener",
    "TwoFactorToken",
    "TwoFactorTokenAttributes",
    "TwoFactorTokenFactory",
    "TwoFactorTokenFactoryInterface",
    "TwoFactorTokenInterface",
    "__version__",
    "answer_denied_pending_sign_in",
    "as_two_factor_provider",
    "email_resend_context_of",
    "prepare_two_factor_provider",
    "prepare_two_factor_provider_for_the_form",
    "secret_binding",
    "two_factor_form_context_of",
]

try:
    __version__ = version("xtr-security-two-factor")
except PackageNotFoundError:  # pragma: no cover
    # Running from a source tree with no installed metadata to read; having no
    # version is better than refusing to import.
    __version__ = "0+unknown"
