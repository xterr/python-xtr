"""Trusting a browser in a test: the manager over an in-process store, and the browser's request.

The manager is the shipped one, its records kept in this process and its time
read off a clock the test moves; a browser is a request carrying the cookie it
holds and the state bag a firewall parks on it, so what the manager stages for
the response is read back off that bag.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, final

from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.sign_in import a_request
from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository,
)
from xtr_security_two_factor.trusted_device._staged_cookie import take_staged_cookie
from xtr_security_two_factor.trusted_device.factor_generation import FactorGeneration
from xtr_security_two_factor.trusted_device.trusted_device_cookie import TrustedDeviceCookie
from xtr_security_two_factor.trusted_device.trusted_device_manager import TrustedDeviceManager

if TYPE_CHECKING:
    from xtr_http_message import ServerRequest

    from xtr_security_two_factor.repository.trusted_device_repository_interface import (
        TrustedDeviceRepositoryInterface,
    )

__all__ = [
    "COOKIE_NAME",
    "FIRST_SEEN",
    "SECRET",
    "Browser",
    "TrustedDevices",
]

#: The secret the validators are hashed with.
SECRET: Final = "a-trusted-device-secret-of-32-bytes-at-least"

#: The name the browser keeps the cookie under.
COOKIE_NAME: Final = "__Host-two_factor_trusted"

#: When every test's clock starts.
FIRST_SEEN: Final = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)

#: What the browser says it is.
_USER_AGENT: Final = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Gecko/20100101 Firefox/133.0"


@final
class Browser:
    """A browser: the cookie it holds, and what each of its requests was handed back."""

    def __init__(self, cookie: str | None = None) -> None:
        """Hold ``cookie``, or none."""
        self.cookie = cookie
        self.bag: dict[str, object] = {}

    def request(self, path: str = "/login") -> ServerRequest:
        """Return a request of this browser for ``path``, with a fresh state bag."""
        self.bag = {}
        request = a_request(path).with_header("User-Agent", _USER_AGENT)
        if self.cookie is not None:
            request = request.with_cookie_params({COOKIE_NAME: self.cookie})
        return request.with_attribute(SecurityRequestAttributes.STATE_BAG, self.bag)

    def take(self) -> TrustedDeviceCookie | None:
        """Return the cookie the last request staged, keeping a set value as a browser does."""
        staged = take_staged_cookie(self.bag)
        if staged is not None:
            self.cookie = staged.value
        return staged


@final
class TrustedDevices:
    """The shipped manager over records kept in this process, on a clock the test moves."""

    def __init__(
        self,
        generation: FactorGeneration | None = None,
        *,
        secret: str | tuple[str, ...] = SECRET,
        lifetime: int = 14 * 86400,
        repository: TrustedDeviceRepositoryInterface | None = None,
    ) -> None:
        """Build the manager, its records kept in ``repository`` or a fresh store."""
        self.clock = MockClock(FIRST_SEEN)
        self.repository: TrustedDeviceRepositoryInterface = (
            repository if repository is not None else TrustedDeviceRepository(self.clock)
        )
        self.dispatcher = EventDispatcher()
        self.manager = TrustedDeviceManager(
            self.repository,
            generation if generation is not None else FactorGeneration(),
            self.dispatcher,
            secret=secret,
            cookie=TrustedDeviceCookie(COOKIE_NAME),
            lifetime=lifetime,
            clock=self.clock,
        )
