"""Registering codes sent by email, when the deployment offers them.

Nothing here is registered unless ``email.enabled``: the provider ``email``,
the sender of the codes, the hasher they are kept under, the limits on how many
are sent, and the mailer writing the email. The addresses' and the codes'
repositories are the persistence's.

The mailer the package ships sends through xtr-mailer, whose bundle is never
brought along — sending mail is the application's to set up — so it is probed,
and a deployment offering the factor without it, and without a mailer of its
own, is refused naming the bundle and the package's ``mailer`` extra. Nothing
here imports xtr-mailer unless that bundle is active.

The codes are hashed, and the sends counted, under ``email.secret``, a
setting only the application can supply: the step builds and boots without
it, and the first code sent or checked names it. So is a secret one of the
step's other settings holds too — the firewalls' throttling, the trusted
browsers', the encryption keys. Each travels as the deployment wrote it,
placeholders and all: the container reads the environment they stand for when
it calls the factory.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Final, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, bundle_active, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_logging_contracts import LoggerInterface
from xtr_rate_limiter import LimiterConfig, RateLimiterFactory
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import SecurityConfig
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_translation_contracts import TranslatorInterface

from xtr_security_two_factor.decorator.as_two_factor_provider import TWO_FACTOR_PROVIDER_TAG
from xtr_security_two_factor.email._lazy_code_generator import code_generator_on_first_use
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.email.code_generator import CodeGenerator
from xtr_security_two_factor.email.code_generator_interface import CodeGeneratorInterface
from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.event_listener.factor_change_notice_listener import (
    FactorChangeNoticeListener,
)
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)

from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator
    from xtr_lock import LockFactory

    from .email_config import EmailConfig
    from .email_send_limit_config import EmailSendLimitConfig
    from .trusted_device_config import TrustedDeviceConfig

__all__ = ["refuse_what_email_cannot_serve", "register_email"]

_NO_MAILER_BUNDLE: Final = (
    "This deployment sends second-factor codes by email (email.enabled=True), but the mailer "
    "bundle is not active, so there is nothing to send them through. Install the package's "
    'mailer extra — uv add "xtr-security-two-factor[mailer]" — and list MailerBundle in the '
    "application's bundles, or name a mailer of the application's own in email.mailer."
)
"""What a deployment offering codes by email with nothing to send them through is told."""


def register_email(
    services: ServiceConfigurator,
    config: TwoFactorConfig,
    builder: ContainerBuilder,
) -> None:
    """Register the codes sent by email, when ``config`` switches them on.

    The shipped mailer is registered only with the mailer bundle active; the
    build is refused in ``process`` otherwise, unless the application names
    a mailer of its own.
    """
    email = config.email
    if not email.enabled:
        return
    throttling_secrets = _throttling_secrets(builder)
    trusted_device = config.trusted_device
    encryption_keys = config.encryption_keys
    _ = services.set(
        _email_code_hasher(email, throttling_secrets, trusted_device, encryption_keys),
    )
    _ = services.set(
        _email_send_limiter(
            email,
            throttling_secrets,
            trusted_device,
            encryption_keys,
            lock_active=bundle_active(builder, "lock"),
        ),
    )
    if email.mailer is not None:
        _ = services.set(email.mailer)
        services.alias(AuthCodeMailerInterface, email.mailer)
    elif bundle_active(builder, "mailer"):
        _register_mailer_auth_code_mailer(
            services,
            email,
            translated=bundle_active(builder, "translation"),
        )
    logging_active = bundle_active(builder, "logging")
    _ = services.set(_code_generator(config, logging_active=logging_active))
    services.alias(CodeGeneratorInterface, CodeGenerator)
    # A singleton, as every provider is: the registry holding it is one.
    _ = services.set(_email_provider(config)).add_tag(
        TWO_FACTOR_PROVIDER_TAG,
        alias=EmailTwoFactorProvider.ALIAS,
        method=AuthenticationMethod.ONE_TIME_PASSWORD,
    )
    _ = services.set(_email_code_resender())
    _ = services.set(_email_enrollment(config))
    if email.notify_factor_changes:
        # On the main dispatcher, where the enrolment routes announce a change;
        # built the first time one is announced.
        _ = services.set(
            _factor_change_notice_listener(logging_active=logging_active),
        ).add_tag(SUBSCRIBER_TAG)


def refuse_what_email_cannot_serve(builder: ContainerBuilder) -> None:
    """Refuse codes by email a deployment has set up nothing to send or to bound.

    Raises:
        InvalidConfigurationError: When the factor is offered with neither the
            mailer bundle active nor a mailer of the application's own; with no
            ``StorageInterface`` service to count the codes sent in; or
            beside a firewall whose second step counts no code submitted
            (``throttling=None``) — the throttle is what bounds the guesses
            across the codes sent.
    """
    email = builder.get_extension_config(TwoFactorConfig).email
    if not email.enabled:
        return
    if email.mailer is None and not bundle_active(builder, "mailer"):
        raise InvalidConfigurationError(_NO_MAILER_BUNDLE)
    if not builder.has(StorageInterface):
        raise InvalidConfigurationError(
            "This deployment sends second-factor codes by email (email.enabled=True), and counts "
            "the codes sent in the application's StorageInterface service, and none is "
            "registered; register one, as the step's throttling needs.",
        )
    security = builder.get_extension_config(SecurityConfig)
    for name, firewall in security.firewalls.items():
        if not firewall.security:
            continue
        for step in firewall.authenticators:
            if isinstance(step, TwoFactorAuthenticatorConfig) and step.throttling is None:
                raise InvalidConfigurationError(
                    f'The second step of the firewall "{name}" counts no code submitted '
                    "(throttling=None), and this deployment sends codes by email "
                    "(email.enabled=True): a code is a few digits, and only the account's "
                    "throttling bounds the guesses across every code sent. Set throttling on the "
                    "firewall's TwoFactorAuthenticatorConfig, or switch email off.",
                )


def _throttling_secrets(builder: ContainerBuilder) -> tuple[str, ...]:
    """Return the secret every firewall's second step counts its codes under, as written."""
    security = builder.get_extension_config(SecurityConfig)
    return tuple(
        step.throttling.secret
        for firewall in security.firewalls.values()
        for step in firewall.authenticators
        if isinstance(step, TwoFactorAuthenticatorConfig)
        and step.throttling is not None
        and step.throttling.secret is not None
    )


def _other_secrets(
    throttling_secrets: Sequence[str],
    trusted_device_secret: str | Sequence[str] | None,
    encryption_keys: Sequence[str],
) -> dict[str, tuple[str, ...]]:
    """Return the secrets the step's other settings hold, by setting name."""
    trusted = (
        (trusted_device_secret,)
        if isinstance(trusted_device_secret, str)
        else tuple(trusted_device_secret or ())
    )
    return {
        "throttling.secret": tuple(throttling_secrets),
        "trusted_device.secret": trusted,
        "encryption_keys": tuple(encryption_keys),
    }


def _email_code_hasher(
    email: EmailConfig,
    throttling_secrets: tuple[str, ...],
    trusted_device: TrustedDeviceConfig,
    encryption_keys: tuple[str, ...],
) -> Callable[[], EmailCodeHasher]:
    """Return the factory of the hasher the codes are kept under."""

    def two_factor_email_code_hasher() -> EmailCodeHasher:
        return EmailCodeHasher(
            email.secret,
            other_secrets=_other_secrets(
                throttling_secrets,
                trusted_device.secret,
                encryption_keys,
            ),
        )

    two_factor_email_code_hasher.__annotations__ = {"return": EmailCodeHasher}
    return named_factory(two_factor_email_code_hasher, "two_factor_email_code_hasher")


def _email_send_limiter(
    email: EmailConfig,
    throttling_secrets: tuple[str, ...],
    trusted_device: TrustedDeviceConfig,
    encryption_keys: tuple[str, ...],
    *,
    lock_active: bool,
) -> Callable[..., EmailSendLimiter]:
    """Return the factory of what holds the codes back, over the application's storage.

    Three counts: the send slot — one code per ``resend_interval``, none
    when it is ``0`` — and the two limits. With the lock bundle active, the
    counts lock through its default factory, so counts shared across
    processes are read and written by one of them at a time; without it,
    within this process only.
    """
    resend_interval = email.resend_interval
    send_limit = email.send_limit
    recipient_send_limit = email.recipient_send_limit

    def two_factor_email_send_limiter(
        storage: StorageInterface,
        clock: ClockInterface,
        lock_factory: LockFactory | None = None,
    ) -> EmailSendLimiter:
        return EmailSendLimiter(
            RateLimiterFactory(
                "two_factor_email_resend",
                LimiterConfig("fixed_window", limit=1, interval=timedelta(seconds=resend_interval))
                if resend_interval > 0
                else LimiterConfig("no_limit"),
                storage,
                lock_factory,
                clock=clock,
            ),
            _limiter_factory(
                "two_factor_email_send",
                send_limit,
                storage,
                lock_factory,
                clock,
            ),
            _limiter_factory(
                "two_factor_email_recipient_send",
                recipient_send_limit,
                storage,
                lock_factory,
                clock,
            ),
            email.secret,
            other_secrets=_other_secrets(
                throttling_secrets,
                trusted_device.secret,
                encryption_keys,
            ),
            clock=clock,
        )

    annotations: dict[str, object] = {
        "storage": StorageInterface,
        "clock": ClockInterface,
        "return": EmailSendLimiter,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if lock_active:
        from xtr_lock import LockFactory  # noqa: PLC0415 — only with the lock bundle active

        annotations["lock_factory"] = LockFactory
    two_factor_email_send_limiter.__annotations__ = annotations
    return named_factory(two_factor_email_send_limiter, "two_factor_email_send_limiter")


def _limiter_factory(
    limiter_name: str,
    limit: EmailSendLimitConfig,
    storage: StorageInterface,
    lock_factory: LockFactory | None,
    clock: ClockInterface,
) -> RateLimiterFactory:
    """Return the factory of the limiters counting under ``limit``, a fixed window."""
    return RateLimiterFactory(
        limiter_name,
        LimiterConfig("fixed_window", limit=limit.limit, interval=limit.interval),
        storage,
        lock_factory,
        clock=clock,
    )


def _register_mailer_auth_code_mailer(
    services: ServiceConfigurator,
    email: EmailConfig,
    *,
    translated: bool,
) -> None:
    """Register the shipped mailer of the codes, over xtr-mailer, translated when it can be."""
    from xtr_mailer import (  # noqa: PLC0415 -- the mailer extra is optional, imported only with its bundle active
        MailerInterface,
    )

    from xtr_security_two_factor.email.mailer import (  # noqa: PLC0415 -- as above
        MailerAuthCodeMailer,
    )

    def two_factor_auth_code_mailer(
        mailer: MailerInterface,
        translator: object | None = None,
    ) -> MailerAuthCodeMailer:
        return MailerAuthCodeMailer(
            mailer,
            sender=email.sender,
            subject=email.subject,
            text_template=email.text_template,
            html_template=email.html_template,
            notice_subject=email.notice_subject,
            notice_text_template=email.notice_text_template,
            notice_html_template=email.notice_html_template,
            translator=cast("TranslatorInterface | None", translator),
        )

    annotations: dict[str, object] = {
        "mailer": MailerInterface,
        "return": MailerAuthCodeMailer,
    }
    # Named only when the translation bundle is active, and never as an
    # optional: the container leaves a parameter annotated ``T | None`` to its
    # default.
    if translated:
        annotations["translator"] = TranslatorInterface
    two_factor_auth_code_mailer.__annotations__ = annotations
    _ = services.set(named_factory(two_factor_auth_code_mailer, "two_factor_auth_code_mailer"))
    services.alias(AuthCodeMailerInterface, MailerAuthCodeMailer)


def _code_generator(
    config: TwoFactorConfig,
    *,
    logging_active: bool,
) -> Callable[..., CodeGenerator]:
    """Return the factory of the sender of the codes, sending codes of the configured shape.

    With the logging bundle active, an email the mailer could not send is
    reported to the application's logger.
    """
    email = config.email
    code_class = config.email_auth_code.classname

    def two_factor_email_code_generator(  # noqa: PLR0913, PLR0917 -- the container fills each, by name: what keeps, hashes, sends, counts, announces and logs a code
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        auth_code_mailer: AuthCodeMailerInterface,
        email_send_limiter: EmailSendLimiter,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
        logger: LoggerInterface | None = None,
    ) -> CodeGenerator:
        return CodeGenerator(
            email_auth_code_repository,
            email_code_hasher,
            auth_code_mailer,
            email_send_limiter,
            event_dispatcher,
            digits=email.digits,
            lifetime=email.lifetime,
            code_class=code_class,
            clock=clock,
            logger=logger,
        )

    annotations: dict[str, object] = {
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
        "email_code_hasher": EmailCodeHasher,
        "auth_code_mailer": AuthCodeMailerInterface,
        "email_send_limiter": EmailSendLimiter,
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": CodeGenerator,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if logging_active:
        annotations["logger"] = LoggerInterface
    two_factor_email_code_generator.__annotations__ = annotations
    return named_factory(two_factor_email_code_generator, "two_factor_email_code_generator")


def _email_provider(config: TwoFactorConfig) -> Callable[..., EmailTwoFactorProvider]:
    """Return the factory of the provider ``email``, reaching the sender on first use.

    The sender is reached through a locator, the first time a code is sent: a
    mailer the deployment misconfigured fails the first email, never every
    second step.
    """
    max_attempts = config.email.max_attempts

    def two_factor_email_provider(
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        code_generators: ServiceLocator[CodeGeneratorInterface],
        clock: ClockInterface,
    ) -> EmailTwoFactorProvider:
        return EmailTwoFactorProvider(
            email_credential_repository,
            email_auth_code_repository,
            email_code_hasher,
            code_generator_on_first_use(code_generators),
            max_attempts=max_attempts,
            clock=clock,
        )

    two_factor_email_provider.__annotations__ = {
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
        "email_code_hasher": EmailCodeHasher,
        "code_generators": ServiceLocator[CodeGeneratorInterface],
        "clock": ClockInterface,
        "return": EmailTwoFactorProvider,
    }
    return named_factory(two_factor_email_provider, "two_factor_email_provider")


def _email_code_resender() -> Callable[..., EmailCodeResender]:
    """Return the factory of the service sending a pending sign-in's code again.

    The sender is reached through a locator, the first time a code is sent
    again or the wait before one read: the page showing the code form reads
    where the code went from the addresses alone.
    """

    def two_factor_email_code_resender(
        email_credential_repository: EmailCredentialRepositoryInterface,
        code_generators: ServiceLocator[CodeGeneratorInterface],
    ) -> EmailCodeResender:
        return EmailCodeResender(
            email_credential_repository,
            code_generator_on_first_use(code_generators),
        )

    two_factor_email_code_resender.__annotations__ = {
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "code_generators": ServiceLocator[CodeGeneratorInterface],
        "return": EmailCodeResender,
    }
    return named_factory(two_factor_email_code_resender, "two_factor_email_code_resender")


def _email_enrollment(config: TwoFactorConfig) -> Callable[..., EmailEnrollment]:
    """Return the factory of the enrolment of an address, of the configured class.

    The sender is reached through a locator, the first time a code is sent,
    as the provider's is.
    """
    max_attempts = config.email.max_attempts
    credential_class = config.email_credential.classname

    def two_factor_email_enrollment(
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        code_generators: ServiceLocator[CodeGeneratorInterface],
        clock: ClockInterface,
    ) -> EmailEnrollment:
        return EmailEnrollment(
            email_credential_repository,
            email_auth_code_repository,
            email_code_hasher,
            code_generator_on_first_use(code_generators),
            max_attempts=max_attempts,
            credential_class=credential_class,
            clock=clock,
        )

    two_factor_email_enrollment.__annotations__ = {
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
        "email_code_hasher": EmailCodeHasher,
        "code_generators": ServiceLocator[CodeGeneratorInterface],
        "clock": ClockInterface,
        "return": EmailEnrollment,
    }
    return named_factory(two_factor_email_enrollment, "two_factor_email_enrollment")


def _factor_change_notice_listener(
    *,
    logging_active: bool,
) -> Callable[..., FactorChangeNoticeListener]:
    """Return the factory of the listener telling a user's address that their factors changed.

    With the logging bundle active, a notice the mailer could not send is
    reported to the application's logger.
    """

    def two_factor_factor_change_notice_listener(
        email_credential_repository: EmailCredentialRepositoryInterface,
        auth_code_mailer: AuthCodeMailerInterface,
        logger: LoggerInterface | None = None,
    ) -> FactorChangeNoticeListener:
        return FactorChangeNoticeListener(email_credential_repository, auth_code_mailer, logger)

    annotations: dict[str, object] = {
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "auth_code_mailer": AuthCodeMailerInterface,
        "return": FactorChangeNoticeListener,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if logging_active:
        annotations["logger"] = LoggerInterface
    two_factor_factor_change_notice_listener.__annotations__ = annotations
    return named_factory(
        two_factor_factor_change_notice_listener,
        "two_factor_factor_change_notice_listener",
    )
