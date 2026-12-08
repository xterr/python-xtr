"""Registering codes sent by email, when the deployment offers them.

Nothing here is registered unless ``email.enabled``: the provider ``email``,
the sender of the codes, the hasher they are kept under, the limits on how many
are sent, and the mailer writing the email. The addresses' and the codes'
repositories are the persistence's. What the codes are hashed and counted
under is built by :mod:`._email_secret_wiring`; the services sending and
checking them by :mod:`._email_service_wiring`.

The mailer the package ships sends through xtr-mailer, whose bundle is never
brought along — sending mail is the application's to set up — so it is probed,
and a deployment offering the factor without it, and without a mailer of its
own, is refused naming the bundle and the package's ``mailer`` extra. Nothing
here imports xtr-mailer unless that bundle is active.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

from xtr_dependency_injection import bundle_active, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import SecurityConfig
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_translation_contracts import TranslatorInterface

from xtr_security_two_factor.decorator.as_two_factor_provider import TWO_FACTOR_PROVIDER_TAG
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.email.code_generator import CodeGenerator
from xtr_security_two_factor.email.code_generator_interface import CodeGeneratorInterface
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from ._email_secret_wiring import email_code_hasher, email_send_limiter, throttling_secrets_of
from ._email_service_wiring import (
    code_generator,
    email_code_resender,
    email_enrollment,
    email_provider,
    factor_change_notice_listener,
)
from .two_factor_authenticator_config import TwoFactorAuthenticatorConfig
from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from .email_config import EmailConfig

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
    throttling_secrets = throttling_secrets_of(builder)
    trusted_device = config.trusted_device
    encryption_keys = config.encryption_keys
    _ = services.set(
        email_code_hasher(email, throttling_secrets, trusted_device, encryption_keys),
    )
    _ = services.set(
        email_send_limiter(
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
    _ = services.set(code_generator(config, logging_active=logging_active))
    services.alias(CodeGeneratorInterface, CodeGenerator)
    # A singleton, as every provider is: the registry holding it is one.
    _ = services.set(email_provider(config)).add_tag(
        TWO_FACTOR_PROVIDER_TAG,
        alias=EmailTwoFactorProvider.ALIAS,
        method=AuthenticationMethod.ONE_TIME_PASSWORD,
    )
    _ = services.set(email_code_resender())
    _ = services.set(email_enrollment(config))
    if email.notify_factor_changes:
        # On the main dispatcher, where the enrolment routes announce a change;
        # built the first time one is announced.
        _ = services.set(
            factor_change_notice_listener(logging_active=logging_active),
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
