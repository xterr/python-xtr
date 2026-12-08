"""The stores the fixture registers, and the application's own mailer of the codes."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import as_service, when_not
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface
from xtr_rate_limiter import InMemoryStorage, StorageInterface

from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface

from .environments import WITHOUT_STORAGE_ENV

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["OwnAuthCodeMailer", "fixture_rate_limiter_storage", "fixture_session_storage"]


@final
class OwnAuthCodeMailer(AuthCodeMailerInterface):
    """The application's own mailer of the codes: it keeps each code rather than mailing it."""

    def __init__(self) -> None:
        self.codes: list[str] = []

    @override
    async def send_auth_code(
        self,
        recipient: str,
        code: str,
        *,
        lifetime: int,
        user: UserInterface,
        realm: str,
        purpose: str,
    ) -> None:
        del recipient, lifetime, user, realm, purpose
        self.codes.append(code)

    @override
    async def send_factor_changed(
        self,
        recipient: str,
        *,
        user: UserInterface,
        realm: str,
        provider: str,
        change: str,
    ) -> None:
        del recipient, user, realm, provider, change


@as_service
def fixture_session_storage() -> SessionStorageInterface:
    """The fixture's session storage, in this process's memory."""
    return MemorySessionStorage()


@as_service
@when_not(WITHOUT_STORAGE_ENV)
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()
