"""What the deployment registers: its stores, its clients, and its answer to the consent question.

The session storage is the application's to register, and so is the storage
the second step counts its codes in. The client is registered
as the server boots: a public one, proving itself with a proof key, registered
for every scope the server knows — ``openid`` among them where the provider of
OpenID Connect is listed, since a client registered for none is handed the
server's default ones alone. The
deployment's consent was given for it, so every sign-in reaching the endpoint
is approved — whether it should have reached the endpoint at all is the
firewall's to decide.
"""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import Injected, as_service, on_boot
from xtr_event_dispatcher import as_event_listener
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

# The dispatcher and the boot hook read these annotations at runtime.
from xtr_security_oauth2_server.bundle import OAuth2ServerConfig
from xtr_security_oauth2_server.event.authorization_request_resolve_event import (
    AuthorizationRequestResolveEvent,
)
from xtr_security_oauth2_server.manager.client_manager_interface import ClientManagerInterface
from xtr_security_oauth2_server.model.client import Client
from xtr_security_oauth2_server.oauth2_events import OAuth2Events
from xtr_security_oauth2_server.value_object.redirect_uri import RedirectUri
from xtr_security_oauth2_server.value_object.scope import Scope

__all__ = [
    "CLIENT_ID",
    "REDIRECT_URI",
    "approve_the_sign_in",
    "fixture_rate_limiter_storage",
    "fixture_session_storage",
    "register_the_client",
]

#: The client every sign-in is driven as.
CLIENT_ID: Final = "my-client"

#: Where the client is sent back to.
REDIRECT_URI: Final = "https://client.test/callback"


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The deployment's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the second step counts its codes in, in this process's memory."""
    return InMemoryStorage()


@on_boot
async def register_the_client(
    clients: Injected[ClientManagerInterface],
    server: Injected[OAuth2ServerConfig],
) -> None:
    """Register the public client, for every scope the server knows."""
    client = Client("A client", CLIENT_ID, None)
    _ = client.set_redirect_uris(RedirectUri(REDIRECT_URI))
    _ = client.set_scopes(*(Scope(name) for name in server.scopes.available))
    await clients.save(client)


@as_event_listener(OAuth2Events.AUTHORIZATION_REQUEST_RESOLVE)
async def approve_the_sign_in(event: AuthorizationRequestResolveEvent) -> None:
    """Approve every request: the consent was given for the one client."""
    _ = event.resolve_authorization(AuthorizationRequestResolveEvent.APPROVED)
