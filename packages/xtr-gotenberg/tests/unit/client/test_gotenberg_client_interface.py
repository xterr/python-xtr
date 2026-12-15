from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.client import GotenbergClientInterface
from xtr_gotenberg.value_object import HealthStatus
from xtr_gotenberg.value_object.version import Version

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface


class _Unreachable:
    """A client written without the interface, which still satisfies it by shape."""

    async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
        raise ConnectionError(endpoint, payload)

    async def health(self) -> HealthStatus:
        return HealthStatus(up=False, details={})

    async def version(self) -> Version:
        return Version.parse("9.14.0")


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Unreachable(), GotenbergClientInterface)


def test_a_class_that_cannot_call_does_not_satisfy_the_interface() -> None:
    class _VersionOnly:
        async def health(self) -> HealthStatus:
            return HealthStatus(up=True, details={})

        async def version(self) -> Version:
            return Version.parse("9.14.0")

    assert not isinstance(_VersionOnly(), GotenbergClientInterface)


def test_a_class_that_cannot_report_its_health_does_not_satisfy_the_interface() -> None:
    class _NoHealth:
        async def call(self, endpoint: str, payload: Payload) -> HttpResponseInterface:
            raise ConnectionError(endpoint, payload)

        async def version(self) -> Version:
            return Version.parse("9.14.0")

    assert not isinstance(_NoHealth(), GotenbergClientInterface)


def test_the_recording_client_is_a_gotenberg_client() -> None:
    assert isinstance(RecordingClient(), GotenbergClientInterface)


@pytest.mark.anyio
async def test_the_recording_client_keeps_each_call_in_order() -> None:
    client = RecordingClient()
    first, second = Payload({"landscape": "true"}, {}), Payload({}, {"Gotenberg-Trace": "t"})

    _ = await client.call("forms/pdf/merge", first)
    _ = await client.call("forms/pdf/split", second)

    assert client.calls == [("forms/pdf/merge", first), ("forms/pdf/split", second)]


@pytest.mark.anyio
async def test_the_recording_client_answers_with_its_response() -> None:
    client = RecordingClient()

    response = await client.call("forms/pdf/merge", Payload({}, {}))

    assert response is client.response


@pytest.mark.anyio
async def test_the_recording_client_runs_the_pinned_release() -> None:
    assert await RecordingClient().version() == Version.parse("9.14.0")


@pytest.mark.anyio
async def test_the_recording_client_is_up() -> None:
    assert (await RecordingClient().health()).up


@pytest.mark.anyio
async def test_the_recording_client_reports_the_health_it_is_given() -> None:
    client = RecordingClient()
    client.health_status = HealthStatus(up=False, details={"chromium": {"status": "down"}})

    assert await client.health() is client.health_status


@pytest.mark.anyio
async def test_the_recording_client_reports_the_version_it_is_given() -> None:
    client = RecordingClient()
    client.server_version = Version.parse("9.15.1")

    assert await client.version() is client.server_version
