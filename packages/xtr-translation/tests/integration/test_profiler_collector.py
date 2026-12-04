"""The translation panel through a real kernel: there with the profiler on, absent with it off."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast

import pytest
from xtr_dependency_injection import Kernel
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_http_kernel.data_collector import DataCollectorTemplates, ProfiledRequest
from xtr_http_kernel.profiler import Profiler
from xtr_translation_contracts import TranslatorInterface

from xtr_translation.bundle import TranslationBundle
from xtr_translation.data_collector import TranslationDataCollector

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio

_APP = "tests.fixtures.app_translation"
_PROFILED = ProfiledRequest(
    request=cast("ServerRequestInterface", object()), status_code=200, headers={}, state={}
)


@pytest.fixture(autouse=True)
def _folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROFILER_TEST_FOLDER", str(tmp_path))


def _kernel(*resources: str) -> Kernel:
    return Kernel(
        _APP,
        env="test",
        bundles={HttpKernelBundle: {"all": True}, TranslationBundle: {"all": True}},
        resources=(_APP, *resources),
    )


async def test_the_collector_joins_the_profiler_when_profiling_is_on() -> None:
    async with await _kernel("tests.fixtures.profiler_on").boot() as booted:
        profiler = await booted.container.get(Profiler)
        templates = await booted.container.get(DataCollectorTemplates)

    assert profiler.has("translation")
    assert templates.template_of("translation") == "@xtr_translation/collector/translation.html.j2"


async def test_a_profiled_request_s_messages_are_collected_merged() -> None:
    async with await _kernel("tests.fixtures.profiler_on").boot() as booted:
        collector = await booted.container.get(TranslationDataCollector)
        translator = await booted.container.get(TranslatorInterface)
        collector.begin_request()

        _ = translator.trans("hello", {"%name%": "Ana"}, locale="fr")
        _ = translator.trans("hello", {"%name%": "Bob"}, locale="fr")
        _ = translator.trans("goodbye", locale="fr")
        _ = translator.trans("nowhere", locale="fr")

        data = collector.late_collect(collector.collect(_PROFILED), _PROFILED)

    messages = cast("list[dict[str, object]]", data["messages"])
    assert [(message["id"], message["state"], message["count"]) for message in messages] == [
        ("hello", 0, 2),
        ("goodbye", 2, 1),
        ("nowhere", 1, 1),
    ]
    assert messages[0]["parameters"] == [{"%name%": "Ana"}, {"%name%": "Bob"}]
    assert messages[1]["fallback_locale"] == "en"
    assert (data["count_defines"], data["count_fallbacks"], data["count_missings"]) == (1, 1, 1)
    assert data["fallback_locales"] == ["en"]


async def test_concurrent_requests_record_apart() -> None:
    async with await _kernel("tests.fixtures.profiler_on").boot() as booted:
        collector = await booted.container.get(TranslationDataCollector)
        translator = await booted.container.get(TranslatorInterface)

        async def request(message: str) -> list[object]:
            collector.begin_request()
            _ = translator.trans(message, locale="fr")
            await asyncio.sleep(0)
            data = collector.late_collect({}, _PROFILED)
            return [entry["id"] for entry in cast("list[dict[str, object]]", data["messages"])]

        first, second = await asyncio.gather(
            asyncio.create_task(request("hello")), asyncio.create_task(request("goodbye"))
        )

    assert (first, second) == (["hello"], ["goodbye"])


async def test_the_collector_is_not_registered_when_profiling_is_off() -> None:
    async with await _kernel().boot() as booted:
        registered = booted.container.has(TranslationDataCollector)

    assert not registered
