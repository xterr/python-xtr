"""The OIDC login's own services: the refresh listener and the generator.

Beside them, the factory the token-generate command is built through, over
every login's generator.
"""

from __future__ import annotations

from collections.abc import Hashable, Mapping
from typing import TYPE_CHECKING, cast

from xtr_security_core import (
    TokenStorageInterface,
)

from ._clock_annotation import clock_annotation
from ._qualified import qualified

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_clock import ClockInterface
    from xtr_dependency_injection import ServiceConfigurator, ServiceKey
    from xtr_security_http.command import OidcTokenGenerateCommand

    from xtr_security.bundle.oidc_configs import OidcTokenGeneratorConfig

__all__ = [
    "oidc_token_generate_command_factory",
    "oidc_token_refresh_listener_name",
    "register_generator",
    "register_refresh_listener",
]


def oidc_token_refresh_listener_name(firewall_name: str) -> str:
    """The qualifier of a firewall's OIDC token-refresh chain listener."""
    return f"{firewall_name}#oidc_token_refresh_listener"


def register_refresh_listener(
    services: ServiceConfigurator,
    firewall_name: str,
    refresher_key: ServiceKey,
) -> None:
    """Register the chain listener that renews a stored login's access token."""
    from xtr_security_http import (  # noqa: PLC0415 -- bare of the oidc extra
        FirewallListenerInterface,
        OidcTokenRefreshListener,
    )

    def oidc_token_refresh_listener(
        storage: TokenStorageInterface,
        refresher: object,
    ) -> OidcTokenRefreshListener:
        return OidcTokenRefreshListener(storage, cast("OidcTokenRefresher", refresher))

    oidc_token_refresh_listener.__annotations__ = {
        "storage": TokenStorageInterface,
        "refresher": qualified(refresher_key),
        "return": OidcTokenRefreshListener,
    }
    oidc_token_refresh_listener.__name__ = f"oidc_token_refresh_listener_{firewall_name}"
    oidc_token_refresh_listener.__qualname__ = oidc_token_refresh_listener.__name__
    qualifier = oidc_token_refresh_listener_name(firewall_name)
    _ = services.set(oidc_token_refresh_listener, qualifier=qualifier, lifetime="scoped")
    services.alias(
        FirewallListenerInterface,
        OidcTokenRefreshListener,
        alias_qualifier=qualifier,
        target_qualifier=qualifier,
    )


def register_generator(
    services: ServiceConfigurator,
    firewall_name: str,
    settings: OidcTokenGeneratorConfig,
    *,
    clock_active: bool,
) -> None:
    """Register the token generator under the firewall's own name.

    The token-generate command collects every generator by that qualifier, so
    its ``--firewall`` option names the firewall whose keys the mint signs
    with. With the clock bundle active, a token is issued on the
    application's clock.
    """
    from xtr_security_http.access_token.oidc import (  # noqa: PLC0415 -- guarded behind the oidc extra
        OidcTokenGenerator,
    )

    def oidc_token_generator(clock: ClockInterface | None = None) -> OidcTokenGenerator:
        import json  # noqa: PLC0415 -- the standard library's reader, beside the gated import

        from joserfc.jwk import (  # noqa: PLC0415 -- guarded behind the oidc extra
            KeySet as JoserfcKeySet,
        )

        return OidcTokenGenerator(
            tuple(settings.algorithms),
            JoserfcKeySet.import_key_set(cast("KeySetSerialization", json.loads(settings.keyset))),
            settings.audience,
            tuple(settings.issuers),
            claim=settings.claim,
            clock=clock,
        )

    oidc_token_generator.__annotations__ = {
        **clock_annotation(clock_active=clock_active),
        "return": OidcTokenGenerator,
    }
    oidc_token_generator.__name__ = f"oidc_token_generator_{firewall_name}"
    oidc_token_generator.__qualname__ = oidc_token_generator.__name__
    _ = services.set(oidc_token_generator, qualifier=firewall_name)


def oidc_token_generate_command_factory(
    *,
    clock_active: bool,
) -> Callable[..., OidcTokenGenerateCommand]:
    """Return the factory the token-generate command is built through.

    It is handed every generator, keyed by the firewall's name each is
    registered under. With the clock bundle active, it is handed the
    application's clock too — the one the generators mint on — so a relative
    not-before is counted on the clock the token is dated by; without it, the
    command counts on the system clock.
    """
    from xtr_security_http.access_token.oidc import (  # noqa: PLC0415 -- guarded behind the oidc extra
        OidcTokenGenerator,
    )
    from xtr_security_http.command import (  # noqa: PLC0415 -- only with a console, behind the oidc extra
        OidcTokenGenerateCommand,
    )

    def oidc_token_generate_command(
        generators: Mapping[Hashable, OidcTokenGenerator],
        clock: ClockInterface | None = None,
    ) -> OidcTokenGenerateCommand:
        return OidcTokenGenerateCommand(generators, clock)

    oidc_token_generate_command.__annotations__ = {
        "generators": Mapping[Hashable, OidcTokenGenerator],
        **clock_annotation(clock_active=clock_active),
        "return": OidcTokenGenerateCommand,
    }
    return oidc_token_generate_command


if TYPE_CHECKING:
    from joserfc._keys import KeySetSerialization
    from xtr_security_http.oidc import OidcTokenRefresher
