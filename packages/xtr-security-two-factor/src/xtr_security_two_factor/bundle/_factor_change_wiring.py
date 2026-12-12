"""Registering the step's guard of a change of factors, and the reader of what a user enrolled.

The step's guard is registered whenever the bundle is active, as what the
family's :class:`~xtr_security_http.authentication.FactorChangeGuardInterface`
resolves to — here, in ``load_extension``, before any bundle's ``process``
registers a fallback. Another package's routes weigh a sign-in by it whether
or not the step's routes serve, so the reader of what a user enrolled is
registered whatever the configuration too, and reached through a locator: it
reads the stores, which refuse to be built until the deployment says where
they live, and so is built only the first time a user's factors are asked.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)

from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors
from xtr_security_two_factor.enrollment.two_factor_change_guard import TwoFactorChangeGuard
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)

from ._kept_factors import KeptFactors

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_factor_change_guard"]


def register_factor_change_guard(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the step's guard of a change of factors, and the reader of what a user enrolled."""
    # The methods a second factor is proven by are written into the guard
    # once every provider is registered.
    _ = services.set(_two_factor_change_guard).set_argument("second_factor_methods", ())
    services.alias(FactorChangeGuardInterface, TwoFactorChangeGuard)
    _ = services.set(_enrolled_factors(KeptFactors.of(config)))


def _two_factor_change_guard(
    trust_resolver: AuthenticationTrustResolverInterface,
    enrolled_factors: ServiceLocator[EnrolledFactors],
    second_factor_methods: tuple[str, ...],
) -> TwoFactorChangeGuard:
    """Build the guard weighing whether a finished sign-in may change the user's factors."""
    return TwoFactorChangeGuard(
        trust_resolver,
        enrolled_factors,
        second_factor_methods=second_factor_methods,
    )


_two_factor_change_guard.__annotations__ = {
    "trust_resolver": AuthenticationTrustResolverInterface,
    "enrolled_factors": ServiceLocator[EnrolledFactors],
    "second_factor_methods": tuple[str, ...],
    "return": TwoFactorChangeGuard,
}


def _enrolled_factors(kept: KeptFactors) -> Callable[..., EnrolledFactors]:
    """Return the factory of the reader of what a user enrolled, over the stores kept.

    A store the deployment does not keep is never asked for: its parameter
    is left unnamed, and the container leaves it at its default.
    """

    def two_factor_enrolled_factors(
        event_dispatcher: EventDispatcherInterface,
        totp_credential_repository: TotpCredentialRepositoryInterface | None = None,
        email_credential_repository: EmailCredentialRepositoryInterface | None = None,
        backup_code_repository: BackupCodeRepositoryInterface | None = None,
    ) -> EnrolledFactors:
        return EnrolledFactors(
            event_dispatcher,
            totp_credential_repository=totp_credential_repository,
            email_credential_repository=email_credential_repository,
            backup_code_repository=backup_code_repository,
        )

    annotations: dict[str, object] = {
        "event_dispatcher": EventDispatcherInterface,
        "return": EnrolledFactors,
    }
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
