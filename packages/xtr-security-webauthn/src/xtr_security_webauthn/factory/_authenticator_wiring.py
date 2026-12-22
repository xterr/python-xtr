"""Registering one firewall's passkey authenticator, and the listener checking its ceremony.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, Target, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security.factory import register_failure_handler, register_success_handler
from xtr_security_http import HttpUtils

from xtr_security_webauthn.authenticator._assertion_lookup import AssertionLookup
from xtr_security_webauthn.authenticator.fallback_webauthn_authenticator import (
    FallbackWebauthnAuthenticator,
)
from xtr_security_webauthn.authenticator.webauthn_authenticator import WebauthnAuthenticator
from xtr_security_webauthn.authenticator_assertion_response_validator import (
    AuthenticatorAssertionResponseValidator,
)
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.event_listener.check_webauthn_credentials_listener import (
    CheckWebauthnCredentialsListener,
)
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator, ServiceKey
    from xtr_security_http.authentication.authentication_failure_handler_interface import (
        AuthenticationFailureHandlerInterface,
    )
    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

    from xtr_security_webauthn.bundle.webauthn_authenticator_config import (
        WebauthnAuthenticatorConfig,
    )

__all__ = ["register_authenticator", "register_check_listener"]


def register_authenticator(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: WebauthnAuthenticatorConfig,
    *,
    signal_unknown_credentials: bool,
) -> ServiceKey:
    """Register the firewall's authenticator; return its key.

    Built per request. One setting chooses its class: with a login page, the
    authenticator sends an unauthenticated request there; without one, the
    stand-in answers it ``401`` in JSON. The signature check every id is put
    through is built here, inline, and handed to it: it is no service, so
    nothing can stand in for it.
    """
    kind = (
        WebauthnAuthenticator if settings.login_path is not None else FallbackWebauthnAuthenticator
    )

    def webauthn_authenticator(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        http_utils: HttpUtils,
        response_factory: ResponseFactoryInterface,
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        user_entities: ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        fake_credentials: ServiceLocator[FakeCredentialGeneratorInterface],
        options_storages: ServiceLocator[OptionsStorageInterface],
        success_answer: object | None = None,
        failure_answer: object | None = None,
    ) -> WebauthnAuthenticator:
        lookup = AssertionLookup(
            credential_records, user_entities, fake_credentials, AssertionSignatureVerifier()
        )
        return kind(
            http_utils,
            response_factory,
            lookup,
            options_storages,
            firewall_name=firewall_name,
            check_path=settings.check_path,
            login_path=settings.login_path,
            realm=settings.realm,
            remember_me=settings.remember_me,
            signal_unknown_credentials=signal_unknown_credentials,
            default_target_path=settings.default_target_path,
            always_use_default_target_path=settings.always_use_default_target_path,
            success_answer=cast("AuthenticationSuccessHandlerInterface | None", success_answer),
            failure_answer=cast("AuthenticationFailureHandlerInterface | None", failure_answer),
        )

    annotations: dict[str, object] = {
        "http_utils": HttpUtils,
        "response_factory": ResponseFactoryInterface,
        "credential_records": ServiceLocator[CredentialRecordRepositoryInterface],
        "user_entities": ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        "fake_credentials": ServiceLocator[FakeCredentialGeneratorInterface],
        "options_storages": ServiceLocator[OptionsStorageInterface],
        "return": kind,
    }
    # Named only when configured, and never as an optional: the container
    # leaves a parameter annotated ``T | None`` to its default. The
    # application's answers are wrapped as every login's handlers are, the
    # success one handed the target settings and the firewall's name.
    if settings.success_answer is not None:
        success = register_success_handler(
            services,
            firewall_name,
            "webauthn",
            options={
                "default_target_path": settings.default_target_path,
                "always_use_default_target_path": settings.always_use_default_target_path,
            },
            handler=settings.success_answer,
        )
        annotations["success_answer"] = Annotated[success[0], Target(success[1])]  # ty: ignore[invalid-type-form] -- runtime marker
    if settings.failure_answer is not None:
        failure = register_failure_handler(
            services, firewall_name, "webauthn", options={}, handler=settings.failure_answer
        )
        annotations["failure_answer"] = Annotated[failure[0], Target(failure[1])]  # ty: ignore[invalid-type-form] -- runtime marker
    webauthn_authenticator.__annotations__ = annotations
    return services.set(
        named_factory(webauthn_authenticator, f"webauthn_authenticator_{firewall_name}"),
        qualifier=firewall_name,
        lifetime="scoped",
    ).key


def register_check_listener(
    services: ServiceConfigurator, firewall_name: str, *, clock_active: bool
) -> None:
    """Register the listener running the ceremony over the firewall's passports.

    On the firewall's own dispatcher: a passport of another firewall never
    carries passkey credentials of this one's. The ceremony and the store are
    reached through locators, built for the first passkey sign-in.
    """
    dispatcher = firewall_dispatcher_name(firewall_name)

    def check_webauthn_credentials_listener(
        assertion_validators: ServiceLocator[AuthenticatorAssertionResponseValidator],
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        clock: ClockInterface | None = None,
    ) -> CheckWebauthnCredentialsListener:
        return CheckWebauthnCredentialsListener(
            assertion_validators, credential_records, clock=clock
        )

    annotations: dict[str, object] = {
        "assertion_validators": ServiceLocator[AuthenticatorAssertionResponseValidator],
        "credential_records": ServiceLocator[CredentialRecordRepositoryInterface],
        "return": CheckWebauthnCredentialsListener,
    }
    if clock_active:
        annotations["clock"] = ClockInterface
    check_webauthn_credentials_listener.__annotations__ = annotations
    _ = services.set(
        named_factory(
            check_webauthn_credentials_listener,
            f"webauthn_check_credentials_listener_{firewall_name}",
        ),
        qualifier=dispatcher,
    ).add_tag(SUBSCRIBER_TAG, dispatcher=dispatcher)
