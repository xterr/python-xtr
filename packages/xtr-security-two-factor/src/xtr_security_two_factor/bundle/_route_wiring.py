"""Registering the step's own routes, and the controllers answering them.

The routes are contributed whatever the configuration — the route loaders are
read before it is — and each controller answers ``404`` while its feature is
off, as a server that never had the route would. So every controller is
registered every time, and reaches what only an enabled feature registers
through a locator, built only when a request needs it.

Each controller is built per request: it reads the request's session, token and
firewall, which belong to one request. The enrolment controllers share one
guard, built per request too, checking each request as the routes promise.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, bundle_active, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authentication.token.storage.token_storage_interface import (
    TokenStorageInterface,
)
from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_security_http.firewall_map_interface import FirewallMapInterface
from xtr_translation_contracts import TranslatorInterface

from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.backup_code.backup_code_manager_interface import (
    BackupCodeManagerInterface,
)
from xtr_security_two_factor.controller._enrollment_guard import (
    EnrollmentGuard,
    EnrollmentSettings,
)
from xtr_security_two_factor.controller._enrollment_page import EnrollmentPage
from xtr_security_two_factor.controller.backup_code_enrollment_controller import (
    BackupCodeEnrollmentController,
)
from xtr_security_two_factor.controller.email_code_resend_controller import (
    EmailCodeResendController,
)
from xtr_security_two_factor.controller.email_enrollment_controller import (
    EmailEnrollmentController,
)
from xtr_security_two_factor.controller.enrollment_status_controller import (
    EnrollmentStatusController,
)
from xtr_security_two_factor.controller.totp_enrollment_controller import (
    TotpEnrollmentController,
)
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

from ._kept_factors import KeptFactors

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_routes"]


def register_routes(
    services: ServiceConfigurator,
    config: TwoFactorConfig,
    builder: ContainerBuilder,
) -> None:
    """Register every controller of the step's routes, and load the routes themselves.

    With the translation bundle active, the message of a refusal is
    translated in the step's domain. The reader of what a user enrolled is
    registered only while the enrolment routes serve: it reads the stores,
    which refuse to be built until the deployment says where they live.
    """
    translated = bundle_active(builder, "translation")
    enrollment = config.enrollment
    _ = services.set(
        _email_code_resend_controller(config, translated=translated),
        lifetime="scoped",
    )
    # The methods a second factor is proven by are written once every
    # provider is registered.
    _ = services.set(
        _enrollment_guard(config, translated=translated),
        lifetime="scoped",
    ).set_argument("second_factor_methods", ())
    if enrollment.enabled:
        _ = services.set(_enrolled_factors(KeptFactors.of(config)))
    _ = services.set(
        _enrollment_page(enabled=enrollment.enabled),
        lifetime="scoped",
    )
    _ = services.set(
        _enrollment_status_controller(enabled=enrollment.enabled),
        lifetime="scoped",
    )
    _ = services.set(
        _totp_enrollment_controller(enabled=enrollment.enabled and config.totp.enabled),
        lifetime="scoped",
    )
    _ = services.set(
        _backup_code_enrollment_controller(
            enabled=enrollment.enabled and config.backup_codes.enabled,
        ),
        lifetime="scoped",
    )
    _ = services.set(
        _email_enrollment_controller(enabled=enrollment.enabled and config.email.enabled),
        lifetime="scoped",
    )
    # The route resources: scanned so the http kernel carries them to setup(),
    # which hands them to the application's routes files.
    services.load("xtr_security_two_factor.routing")


def _email_code_resend_controller(
    config: TwoFactorConfig,
    *,
    translated: bool,
) -> Callable[..., EmailCodeResendController]:
    """Return the factory of the controller sending a pending sign-in's code again."""
    enabled = config.email.enabled
    csrf_header = config.enrollment.csrf_header

    def two_factor_email_code_resend_controller(
        email_code_resenders: ServiceLocator[EmailCodeResender],
        csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
        translator: object | None = None,
    ) -> EmailCodeResendController:
        return EmailCodeResendController(
            email_code_resenders,
            csrf_token_managers,
            enabled=enabled,
            csrf_header=csrf_header,
            translator=cast("TranslatorInterface | None", translator),
        )

    annotations: dict[str, object] = {
        "email_code_resenders": ServiceLocator[EmailCodeResender],
        "csrf_token_managers": ServiceLocator[CsrfTokenManagerInterface],
        "return": EmailCodeResendController,
    }
    # Named only when the translation bundle is active, and never as an
    # optional: the container leaves a parameter annotated ``T | None`` to its
    # default.
    if translated:
        annotations["translator"] = TranslatorInterface
    two_factor_email_code_resend_controller.__annotations__ = annotations
    return named_factory(
        two_factor_email_code_resend_controller,
        "two_factor_email_code_resend_controller",
    )


def _enrollment_guard(
    config: TwoFactorConfig,
    *,
    translated: bool,
) -> Callable[..., EnrollmentGuard]:
    """Return the factory of the guard every enrolment controller checks a request through."""
    enrollment = config.enrollment

    def two_factor_enrollment_guard(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        token_storage: TokenStorageInterface,
        firewall_map: FirewallMapInterface,
        firewalls: ServiceLocator[TwoFactorFirewall],
        throttlings: ServiceLocator[TwoFactorThrottlingListener],
        csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
        trust_resolver: AuthenticationTrustResolverInterface,
        enrolled_factors: ServiceLocator[EnrolledFactors],
        clock: ClockInterface,
        second_factor_methods: tuple[str, ...],
        translator: object | None = None,
    ) -> EnrollmentGuard:
        return EnrollmentGuard(
            token_storage,
            firewall_map,
            firewalls,
            throttlings,
            csrf_token_managers,
            trust_resolver,
            enrolled_factors,
            settings=EnrollmentSettings(
                page=enrollment.page,
                csrf_token_id=enrollment.csrf_token_id,
                csrf_parameter=enrollment.csrf_parameter,
                csrf_header=enrollment.csrf_header,
                second_factor_methods=frozenset(second_factor_methods),
                result_lifetime=enrollment.result_lifetime,
                secret_display_lifetime=enrollment.secret_display_lifetime,
            ),
            clock=clock,
            translator=cast("TranslatorInterface | None", translator),
        )

    annotations: dict[str, object] = {
        "token_storage": TokenStorageInterface,
        "firewall_map": FirewallMapInterface,
        "firewalls": ServiceLocator[TwoFactorFirewall],
        "throttlings": ServiceLocator[TwoFactorThrottlingListener],
        "csrf_token_managers": ServiceLocator[CsrfTokenManagerInterface],
        "trust_resolver": AuthenticationTrustResolverInterface,
        "enrolled_factors": ServiceLocator[EnrolledFactors],
        "clock": ClockInterface,
        "second_factor_methods": tuple[str, ...],
        "return": EnrollmentGuard,
    }
    # As above: named only with the translation bundle active.
    if translated:
        annotations["translator"] = TranslatorInterface
    two_factor_enrollment_guard.__annotations__ = annotations
    return named_factory(two_factor_enrollment_guard, "two_factor_enrollment_guard")


def _enrolled_factors(kept: KeptFactors) -> Callable[..., EnrolledFactors]:
    """Return the factory of the reader of what a user enrolled, over the stores kept.

    A store the deployment does not keep is never asked for: its parameter
    is left unnamed, and the container leaves it at its default.
    """

    def two_factor_enrolled_factors(
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
    ) -> EnrolledFactors:
        return EnrolledFactors(
            totp_credential_repository=totp_credential_repository,
            email_credential_repository=email_credential_repository,
            backup_code_repository=backup_code_repository,
        )

    annotations: dict[str, object] = {"return": EnrolledFactors}
    # Named only when kept, and never as an optional: the container leaves a
    # parameter annotated ``T | None`` to its default.
    if kept.totp_credentials:
        annotations["totp_credential_repository"] = TotpCredentialRepositoryInterface
    if kept.email:
        annotations["email_credential_repository"] = EmailCredentialRepositoryInterface
    if kept.backup_codes:
        annotations["backup_code_repository"] = BackupCodeRepositoryInterface
    two_factor_enrolled_factors.__annotations__ = annotations
    return named_factory(two_factor_enrolled_factors, "two_factor_enrolled_factors")


def _enrollment_page(*, enabled: bool) -> Callable[..., EnrollmentPage]:
    """Return the factory of what an enrolment page is read through."""

    def two_factor_enrollment_page(
        guard: EnrollmentGuard,
        totp_enrollments: ServiceLocator[TotpEnrollment],
        clock: ClockInterface,
    ) -> EnrollmentPage:
        return EnrollmentPage(guard, totp_enrollments, clock, enabled=enabled)

    two_factor_enrollment_page.__annotations__ = {
        "guard": EnrollmentGuard,
        "totp_enrollments": ServiceLocator[TotpEnrollment],
        "clock": ClockInterface,
        "return": EnrollmentPage,
    }
    return named_factory(two_factor_enrollment_page, "two_factor_enrollment_page")


def _enrollment_status_controller(*, enabled: bool) -> Callable[..., EnrollmentStatusController]:
    """Return the factory of the controller telling a user's factors."""

    def two_factor_enrollment_status_controller(
        guard: EnrollmentGuard,
    ) -> EnrollmentStatusController:
        return EnrollmentStatusController(guard, enabled=enabled)

    two_factor_enrollment_status_controller.__annotations__ = {
        "guard": EnrollmentGuard,
        "return": EnrollmentStatusController,
    }
    return named_factory(
        two_factor_enrollment_status_controller,
        "two_factor_enrollment_status_controller",
    )


def _totp_enrollment_controller(*, enabled: bool) -> Callable[..., TotpEnrollmentController]:
    """Return the factory of the controller enrolling an authenticator app."""

    def two_factor_totp_enrollment_controller(
        guard: EnrollmentGuard,
        totp_enrollments: ServiceLocator[TotpEnrollment],
        event_dispatcher: EventDispatcherInterface,
    ) -> TotpEnrollmentController:
        return TotpEnrollmentController(
            guard,
            totp_enrollments,
            event_dispatcher,
            enabled=enabled,
        )

    two_factor_totp_enrollment_controller.__annotations__ = {
        "guard": EnrollmentGuard,
        "totp_enrollments": ServiceLocator[TotpEnrollment],
        "event_dispatcher": EventDispatcherInterface,
        "return": TotpEnrollmentController,
    }
    return named_factory(
        two_factor_totp_enrollment_controller,
        "two_factor_totp_enrollment_controller",
    )


def _backup_code_enrollment_controller(
    *,
    enabled: bool,
) -> Callable[..., BackupCodeEnrollmentController]:
    """Return the factory of the controller issuing backup codes."""

    def two_factor_backup_code_enrollment_controller(
        guard: EnrollmentGuard,
        backup_code_managers: ServiceLocator[BackupCodeManagerInterface],
        event_dispatcher: EventDispatcherInterface,
    ) -> BackupCodeEnrollmentController:
        return BackupCodeEnrollmentController(
            guard,
            backup_code_managers,
            event_dispatcher,
            enabled=enabled,
        )

    two_factor_backup_code_enrollment_controller.__annotations__ = {
        "guard": EnrollmentGuard,
        "backup_code_managers": ServiceLocator[BackupCodeManagerInterface],
        "event_dispatcher": EventDispatcherInterface,
        "return": BackupCodeEnrollmentController,
    }
    return named_factory(
        two_factor_backup_code_enrollment_controller,
        "two_factor_backup_code_enrollment_controller",
    )


def _email_enrollment_controller(*, enabled: bool) -> Callable[..., EmailEnrollmentController]:
    """Return the factory of the controller enrolling an email address."""

    def two_factor_email_enrollment_controller(
        guard: EnrollmentGuard,
        email_enrollments: ServiceLocator[EmailEnrollment],
        event_dispatcher: EventDispatcherInterface,
    ) -> EmailEnrollmentController:
        return EmailEnrollmentController(
            guard,
            email_enrollments,
            event_dispatcher,
            enabled=enabled,
        )

    two_factor_email_enrollment_controller.__annotations__ = {
        "guard": EnrollmentGuard,
        "email_enrollments": ServiceLocator[EmailEnrollment],
        "event_dispatcher": EventDispatcherInterface,
        "return": EmailEnrollmentController,
    }
    return named_factory(
        two_factor_email_enrollment_controller,
        "two_factor_email_enrollment_controller",
    )
