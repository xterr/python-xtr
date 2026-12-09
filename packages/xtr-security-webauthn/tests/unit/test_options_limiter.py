"""The count a firewall's requests for options are kept under, per client."""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, final

import pytest
from xtr_clock import MockClock
from xtr_http_message import ServerRequest
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory

from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_rate_limiter import LimiterInterface

pytestmark = pytest.mark.anyio

_NOW = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)
_SECRET = "a-secret-long-enough-for-an-hmac-key-0123456789"


@final
class _RecordingFactory:
    """Hands out the real limiters, remembering every key asked for."""

    def __init__(self, limit: int) -> None:
        self.keys: list[str] = []
        clock = MockClock(_NOW)
        self._factory = RateLimiterFactory(
            "main#webauthn_options",
            LimiterConfig("fixed_window", limit=limit, interval="1 minute"),
            InMemoryStorage(clock),
            clock=clock,
        )

    def create(self, key: str | None = None) -> LimiterInterface:
        assert key is not None
        self.keys.append(key)
        return self._factory.create(key)


def _from(address: str) -> ServerRequest:
    return ServerRequest("POST", "https://testserver/", server_params={"client": (address, 1)})


def _limiter(
    factory: _RecordingFactory,
    secret: str | None = _SECRET,
    *,
    decoy_secrets: str | tuple[str, ...] | None = None,
) -> OptionsLimiter:
    return OptionsLimiter(
        factory, secret, firewall_name="main", decoy_secrets=decoy_secrets, clock=MockClock(_NOW)
    )


async def test_a_client_is_counted_up_to_the_limit_then_told_how_long_to_wait() -> None:
    limiter = _limiter(_RecordingFactory(limit=2))

    waits = [await limiter.consume(_from("203.0.113.7")) for _ in range(3)]

    assert waits[:2] == [0, 0]
    assert 0 < waits[2] <= 60


async def test_ipv6_neighbours_in_one_64_share_a_count() -> None:
    limiter = _limiter(_RecordingFactory(limit=1))

    first = await limiter.consume(_from("2001:db8:1:2::1"))
    neighbour = await limiter.consume(_from("2001:db8:1:2::ffff"))

    assert first == 0
    assert neighbour > 0


async def test_clients_apart_are_counted_apart() -> None:
    limiter = _limiter(_RecordingFactory(limit=1))

    assert await limiter.consume(_from("203.0.113.7")) == 0
    assert await limiter.consume(_from("203.0.113.8")) == 0


async def test_the_store_never_holds_an_address() -> None:
    factory = _RecordingFactory(limit=5)

    _ = await _limiter(factory).consume(_from("203.0.113.7"))
    _ = await _limiter(factory, secret=_SECRET + "-other").consume(_from("203.0.113.7"))

    assert len(factory.keys) == 2
    assert all("203.0.113.7" not in key for key in factory.keys)
    assert factory.keys[0] != factory.keys[1]


@pytest.mark.parametrize("secret", [None, ""])
async def test_a_missing_secret_is_refused_when_a_client_is_first_counted(
    secret: str | None,
) -> None:
    limiter = _limiter(_RecordingFactory(limit=1), secret=secret)

    with pytest.raises(InvalidConfigurationError, match=r"options_throttling\.secret"):
        _ = await limiter.consume(_from("203.0.113.7"))


async def test_a_secret_under_32_bytes_is_refused_when_a_client_is_first_counted() -> None:
    limiter = _limiter(_RecordingFactory(limit=1), secret="x" * 31)

    with pytest.raises(InvalidConfigurationError, match=r"options_throttling\.secret"):
        _ = await limiter.consume(_from("203.0.113.7"))


@pytest.mark.parametrize(
    "decoy_secrets",
    [_SECRET, (_SECRET, "another-long-enough-decoy-secret-0123")],
    ids=["one", "several"],
)
async def test_a_secret_the_decoys_are_made_with_is_refused_naming_both_settings(
    decoy_secrets: str | tuple[str, ...],
) -> None:
    limiter = _limiter(_RecordingFactory(limit=1), decoy_secrets=decoy_secrets)

    with pytest.raises(InvalidConfigurationError, match="fake_credentials_secret"):
        _ = await limiter.consume(_from("203.0.113.7"))


async def test_a_secret_apart_from_every_decoy_secret_counts() -> None:
    limiter = _limiter(
        _RecordingFactory(limit=1), decoy_secrets="a-decoy-secret-apart-from-the-counted-one-0123"
    )

    assert await limiter.consume(_from("203.0.113.7")) == 0
