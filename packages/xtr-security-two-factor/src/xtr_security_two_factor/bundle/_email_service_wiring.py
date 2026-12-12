"""Building the services that send and check the codes sent by email.

The sender of the codes is reached through a locator by the provider, the
resender and the enrolment, the first time a code is sent: a mailer the
deployment misconfigured fails the first email, never every second step.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_logging_contracts import LoggerInterface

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
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from .two_factor_config import TwoFactorConfig

__all__ = [
    "code_generator",
    "email_code_resender",
    "email_enrollment",
    "email_provider",
    "factor_change_notice_listener",
]


def code_generator(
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


def email_provider(config: TwoFactorConfig) -> Callable[..., EmailTwoFactorProvider]:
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


def email_code_resender() -> Callable[..., EmailCodeResender]:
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


def email_enrollment(config: TwoFactorConfig) -> Callable[..., EmailEnrollment]:
    """Return the factory of the enrolment of an address, of the configured class.

    The sender is reached through a locator, the first time a code is sent,
    as the provider's is.
    """
    max_attempts = config.email.max_attempts
    credential_class = config.email_credential.classname

    def two_factor_email_enrollment(  # noqa: PLR0913, PLR0917 -- the container fills each, by name: what keeps, hashes, sends and announces an address, and the clock
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        code_generators: ServiceLocator[CodeGeneratorInterface],
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
    ) -> EmailEnrollment:
        return EmailEnrollment(
            email_credential_repository,
            email_auth_code_repository,
            email_code_hasher,
            code_generator_on_first_use(code_generators),
            event_dispatcher,
            max_attempts=max_attempts,
            credential_class=credential_class,
            clock=clock,
        )

    two_factor_email_enrollment.__annotations__ = {
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
        "email_code_hasher": EmailCodeHasher,
        "code_generators": ServiceLocator[CodeGeneratorInterface],
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": EmailEnrollment,
    }
    return named_factory(two_factor_email_enrollment, "two_factor_email_enrollment")


def factor_change_notice_listener(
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
