"""Registering the ceremonies: their options, where those wait, and the checks of a response.

A setting only the application can supply — the relying party id, the decoys'
secret — travels on the definition as written, placeholders and all, and is
read when the service needing it is first built: the bundle builds and boots
without it, and the first ceremony names it.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import bundle_active, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_logging_contracts import LoggerInterface

from xtr_security_webauthn.authenticator_assertion_response_validator import (
    AuthenticatorAssertionResponseValidator,
)
from xtr_security_webauthn.authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.fake_credential.simple_fake_credential_generator import (
    SimpleFakeCredentialGenerator,
)
from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
)
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity

from ._no_persistence import CONFIG_FILE
from ._origins import refuse_origins_outside

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

    from xtr_security_webauthn.ceremony_step.top_origin_validator_interface import (
        TopOriginValidatorInterface,
    )
    from xtr_security_webauthn.counter.counter_checker_interface import CounterCheckerInterface

    from .webauthn_config import WebauthnConfig

__all__ = ["register_ceremonies", "required_rp_id"]


def required_rp_id(rp_id: str) -> str:
    """Return ``rp_id``, read once the service needing it is built.

    Raises:
        InvalidConfigurationError: When it is empty.
    """
    if not rp_id:
        raise InvalidConfigurationError(
            f'The setting "rp_id" is empty: write the site\'s domain in {CONFIG_FILE} — '
            'rp_id=env("WEBAUTHN_RP_ID") — every passkey is made for it.'
        )
    return rp_id


def register_ceremonies(
    services: ServiceConfigurator, config: WebauthnConfig, builder: ContainerBuilder
) -> None:
    """Register the options factories, the decoys, and the ceremony checking a response."""
    _ = services.set(_request_options_factory(config)).set_argument("rp_id", config.rp_id)
    _ = (
        services.set(_creation_options_factory(config))
        .set_argument("rp_id", config.rp_id)
        .set_argument("rp_name", config.rp_name)
    )
    _ = services.set(_fake_credential_generator).set_argument(
        "secret", config.fake_credentials_secret
    )
    services.alias(FakeCredentialGeneratorInterface, SimpleFakeCredentialGenerator)
    for named in (config.top_origin_validator, config.counter_checker):
        if named is not None and not builder.has(named):
            _ = services.set(named)
    _ = (
        services.set(_ceremony_step_manager_factory(config))
        .set_argument("rp_id", config.rp_id)
        .set_argument("allowed_origins", config.allowed_origins)
    )
    logged = bundle_active(builder, "logging")
    _ = services.set(_attestation_validator(config, logged=logged))
    _ = services.set(_assertion_validator(logged=logged))


def _request_options_factory(
    config: WebauthnConfig,
) -> Callable[..., PublicKeyCredentialRequestOptionsFactory]:
    profiles = dict(config.request_profiles)

    def webauthn_request_options_factory(
        rp_id: str, event_dispatcher: EventDispatcherInterface
    ) -> PublicKeyCredentialRequestOptionsFactory:
        return PublicKeyCredentialRequestOptionsFactory(
            required_rp_id(rp_id), event_dispatcher, profiles
        )

    webauthn_request_options_factory.__annotations__ = {
        "rp_id": str,
        "event_dispatcher": EventDispatcherInterface,
        "return": PublicKeyCredentialRequestOptionsFactory,
    }
    return named_factory(webauthn_request_options_factory, "webauthn_request_options_factory")


def _creation_options_factory(
    config: WebauthnConfig,
) -> Callable[..., PublicKeyCredentialCreationOptionsFactory]:
    profiles = dict(config.creation_profiles)

    def webauthn_creation_options_factory(
        rp_id: str, rp_name: str, event_dispatcher: EventDispatcherInterface
    ) -> PublicKeyCredentialCreationOptionsFactory:
        required = required_rp_id(rp_id)
        rp = PublicKeyCredentialRpEntity(id=required, name=rp_name or required)
        return PublicKeyCredentialCreationOptionsFactory(rp, event_dispatcher, profiles)

    webauthn_creation_options_factory.__annotations__ = {
        "rp_id": str,
        "rp_name": str,
        "event_dispatcher": EventDispatcherInterface,
        "return": PublicKeyCredentialCreationOptionsFactory,
    }
    return named_factory(webauthn_creation_options_factory, "webauthn_creation_options_factory")


def _fake_credential_generator(secret: object) -> SimpleFakeCredentialGenerator:
    """Build the decoys' generator over the secrets as the environment gives them."""
    return SimpleFakeCredentialGenerator(cast("str | tuple[str, ...] | None", secret))


_fake_credential_generator.__annotations__ = {
    "secret": object,
    "return": SimpleFakeCredentialGenerator,
}


def _ceremony_step_manager_factory(
    config: WebauthnConfig,
) -> Callable[..., CeremonyStepManagerFactory]:
    """Return the factory of the ceremonies, weighing every origin against the relying party.

    The signature check both a sign-in's early check and its ceremony run
    through is built here, inline: it is no service, so nothing can stand in
    for it.
    """
    allow_subdomains = config.allow_subdomains
    trust_anchors = config.trust_anchors

    def webauthn_ceremony_step_manager_factory(
        rp_id: str,
        allowed_origins: tuple[str, ...],
        clock: ClockInterface,
        top_origin_validator: object | None = None,
        counter_checker: object | None = None,
    ) -> CeremonyStepManagerFactory:
        refuse_origins_outside(
            required_rp_id(rp_id), allowed_origins, allow_subdomains=allow_subdomains
        )
        return CeremonyStepManagerFactory(
            allowed_origins=allowed_origins,
            allow_subdomains=allow_subdomains,
            top_origin_validator=cast("TopOriginValidatorInterface | None", top_origin_validator),
            trust_anchors=trust_anchors,
            counter_checker=cast("CounterCheckerInterface | None", counter_checker),
            signature_verifier=AssertionSignatureVerifier(),
            clock=clock,
        )

    annotations: dict[str, object] = {
        "rp_id": str,
        "allowed_origins": tuple[str, ...],
        "clock": ClockInterface,
        "return": CeremonyStepManagerFactory,
    }
    # Named only when configured, and never as an optional: the container
    # leaves a parameter annotated ``T | None`` to its default.
    if config.top_origin_validator is not None:
        annotations["top_origin_validator"] = config.top_origin_validator
    if config.counter_checker is not None:
        annotations["counter_checker"] = config.counter_checker
    webauthn_ceremony_step_manager_factory.__annotations__ = annotations
    return named_factory(
        webauthn_ceremony_step_manager_factory, "webauthn_ceremony_step_manager_factory"
    )


def _attestation_validator(
    config: WebauthnConfig, *, logged: bool
) -> Callable[..., AuthenticatorAttestationResponseValidator]:
    record_class = config.credential_record.classname

    def webauthn_attestation_validator(
        ceremony_step_manager_factory: CeremonyStepManagerFactory,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
        logger: object | None = None,
    ) -> AuthenticatorAttestationResponseValidator:
        return AuthenticatorAttestationResponseValidator(
            ceremony_step_manager_factory,
            event_dispatcher,
            credential_record_class=record_class,
            logger=cast("LoggerInterface | None", logger),
            clock=clock,
        )

    annotations: dict[str, object] = {
        "ceremony_step_manager_factory": CeremonyStepManagerFactory,
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": AuthenticatorAttestationResponseValidator,
    }
    if logged:
        annotations["logger"] = LoggerInterface
    webauthn_attestation_validator.__annotations__ = annotations
    return named_factory(webauthn_attestation_validator, "webauthn_attestation_validator")


def _assertion_validator(*, logged: bool) -> Callable[..., AuthenticatorAssertionResponseValidator]:
    def webauthn_assertion_validator(
        ceremony_step_manager_factory: CeremonyStepManagerFactory,
        event_dispatcher: EventDispatcherInterface,
        logger: object | None = None,
    ) -> AuthenticatorAssertionResponseValidator:
        return AuthenticatorAssertionResponseValidator(
            ceremony_step_manager_factory,
            event_dispatcher,
            logger=cast("LoggerInterface | None", logger),
        )

    annotations: dict[str, object] = {
        "ceremony_step_manager_factory": CeremonyStepManagerFactory,
        "event_dispatcher": EventDispatcherInterface,
        "return": AuthenticatorAssertionResponseValidator,
    }
    if logged:
        annotations["logger"] = LoggerInterface
    webauthn_assertion_validator.__annotations__ = annotations
    return named_factory(webauthn_assertion_validator, "webauthn_assertion_validator")
