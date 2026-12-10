"""Registering what one firewall's passkey sign-in adds around its authenticator.

The options listener joins the firewall's chain; the firewall's count of options
asked, the drop of a session's pending registrations, and the settings the
passkey routes read of the firewall are its own too.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher.bundle import SUBSCRIBER_TAG
from xtr_http_kernel.bridge import StarletteHttpFactoryInterface
from xtr_http_message_contracts.factory import ResponseFactoryInterface
from xtr_rate_limiter import LimiterConfig, RateLimiterFactory
from xtr_rate_limiter.storage.storage_interface import StorageInterface
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security_http import HttpUtils
from xtr_security_http.firewall.firewall_listener_interface import FirewallListenerInterface

from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn.event_listener.drop_pending_registration_listener import (
    DropPendingRegistrationListener,
)
from xtr_security_webauthn.fake_credential.fake_credential_generator_interface import (
    FakeCredentialGeneratorInterface,
)
from xtr_security_webauthn.firewall._offered_credentials import OfferedCredentials
from xtr_security_webauthn.firewall.assertion_options_listener import AssertionOptionsListener
from xtr_security_webauthn.options.public_key_credential_request_options_factory import (
    PublicKeyCredentialRequestOptionsFactory,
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
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator
    from xtr_lock import LockFactory

    from xtr_security_webauthn.bundle.webauthn_authenticator_config import (
        WebauthnAuthenticatorConfig,
    )
    from xtr_security_webauthn.user_identifier_normalizer_interface import (
        UserIdentifierNormalizerInterface,
    )

__all__ = ["register_drop_listener", "register_options_limiter", "register_options_listener"]


def register_options_limiter(  # noqa: PLR0913 -- the firewall, its settings, and the secrets it reads
    services: ServiceConfigurator,
    firewall_name: str,
    settings: WebauthnAuthenticatorConfig,
    *,
    decoy_secrets: str | tuple[str, ...] | None,
    lock_active: bool,
    clock_active: bool,
) -> str | None:
    """Register the firewall's count of options asked; return its qualifier, ``None`` if off.

    A fixed window per client, over the application's storage, read when the
    first request is counted. Its secret travels as written, placeholders and
    all, and is checked then, as are the decoys' secrets it must differ from.
    With the lock bundle active, the count locks
    across processes; with the clock bundle active, it counts on the
    application's clock.
    """
    throttling = settings.options_throttling
    if throttling is None:
        return None
    limiter_name = f"{firewall_name}#webauthn_options"

    def webauthn_options_limiter(
        storage: StorageInterface,
        secret: str | None,
        decoy_secrets: object,
        clock: ClockInterface | None = None,
        lock_factory: LockFactory | None = None,
    ) -> OptionsLimiter:
        return OptionsLimiter(
            RateLimiterFactory(
                limiter_name,
                LimiterConfig("fixed_window", limit=throttling.limit, interval=throttling.interval),
                storage,
                lock_factory,
                clock=clock,
            ),
            secret,
            firewall_name=firewall_name,
            decoy_secrets=cast("str | tuple[str, ...] | None", decoy_secrets),
            clock=clock,
        )

    annotations: dict[str, object] = {
        "storage": StorageInterface,
        "secret": str,
        "decoy_secrets": object,
        "return": OptionsLimiter,
    }
    # Named only when its bundle is active, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if clock_active:
        annotations["clock"] = ClockInterface
    if lock_active:
        from xtr_lock import LockFactory  # noqa: PLC0415 -- only with the lock bundle active

        annotations["lock_factory"] = LockFactory
    webauthn_options_limiter.__annotations__ = annotations
    _ = (
        services.set(
            named_factory(webauthn_options_limiter, f"webauthn_options_limiter_{firewall_name}"),
            qualifier=firewall_name,
        )
        .set_argument("secret", throttling.secret)
        .set_argument("decoy_secrets", decoy_secrets)
    )
    return firewall_name


def register_options_listener(  # noqa: PLR0913 -- the firewall, its settings, and what its wiring reads
    services: ServiceConfigurator,
    builder: ContainerBuilder,
    firewall_name: str,
    settings: WebauthnAuthenticatorConfig,
    options_limiter: str | None,
    *,
    clock_active: bool,
) -> str:
    """Register the listener answering the firewall's options path; return its qualifier.

    Built per request, as every step of a chain is. Everything that may refuse
    is reached through a locator, so the firewall's other requests are served
    whatever it would refuse. The application's identifier rule is asked for
    by type only when it named one.
    """
    qualifier = f"{firewall_name}#webauthn_options_listener"
    normalizer = settings.identifier_normalizer
    if normalizer is not None and not builder.has(normalizer):
        _ = services.set(normalizer)

    def webauthn_options_listener(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        http_utils: HttpUtils,
        bridge: StarletteHttpFactoryInterface,
        response_factory: ResponseFactoryInterface,
        request_options_factories: ServiceLocator[PublicKeyCredentialRequestOptionsFactory],
        options_storages: ServiceLocator[OptionsStorageInterface],
        user_entities: ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
        fake_credentials: ServiceLocator[FakeCredentialGeneratorInterface],
        options_limiters: ServiceLocator[OptionsLimiter],
        clock: ClockInterface | None = None,
        identifier_normalizer: object | None = None,
    ) -> AssertionOptionsListener:
        return AssertionOptionsListener(
            http_utils,
            bridge,
            response_factory,
            request_options_factories,
            options_storages,
            OfferedCredentials(user_entities, credential_records, fake_credentials),
            options_limiters,
            firewall_name=firewall_name,
            options_path=settings.options_path,
            realm=settings.realm,
            request_profile=settings.request_profile,
            user_verification=settings.user_verification,
            identifier_normalizer=cast(
                "UserIdentifierNormalizerInterface | None", identifier_normalizer
            ),
            options_limiter=options_limiter,
            clock=clock,
        )

    annotations: dict[str, object] = {
        "http_utils": HttpUtils,
        "bridge": StarletteHttpFactoryInterface,
        "response_factory": ResponseFactoryInterface,
        "request_options_factories": ServiceLocator[PublicKeyCredentialRequestOptionsFactory],
        "options_storages": ServiceLocator[OptionsStorageInterface],
        "user_entities": ServiceLocator[PublicKeyCredentialUserEntityRepositoryInterface],
        "credential_records": ServiceLocator[CredentialRecordRepositoryInterface],
        "fake_credentials": ServiceLocator[FakeCredentialGeneratorInterface],
        "options_limiters": ServiceLocator[OptionsLimiter],
        "return": AssertionOptionsListener,
    }
    if clock_active:
        annotations["clock"] = ClockInterface
    if normalizer is not None:
        annotations["identifier_normalizer"] = normalizer
    webauthn_options_listener.__annotations__ = annotations
    _ = services.set(
        named_factory(webauthn_options_listener, f"webauthn_options_listener_{firewall_name}"),
        qualifier=qualifier,
        lifetime="scoped",
    )
    services.alias(
        FirewallListenerInterface,
        AssertionOptionsListener,
        alias_qualifier=qualifier,
        target_qualifier=qualifier,
    )
    return qualifier


def register_drop_listener(services: ServiceConfigurator, firewall_name: str) -> None:
    """Register the listener dropping a session's pending registrations at its sign-ins and out.

    On the firewall's own dispatcher, where its sign-ins and sign-outs are
    announced.
    """
    dispatcher = firewall_dispatcher_name(firewall_name)
    _ = services.set(DropPendingRegistrationListener, qualifier=dispatcher).add_tag(
        SUBSCRIBER_TAG, dispatcher=dispatcher
    )
