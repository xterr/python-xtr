"""The switcher that moves every locale-aware service to one locale at once."""

from __future__ import annotations

import asyncio
import contextvars
from typing import final, override

import pytest
from xtr_service_contracts import ResetInterface, UnitParticipantInterface
from xtr_translation_contracts import LocaleAwareInterface

from xtr_translation.locale_switcher import LocaleSwitcher
from xtr_translation.translator import Translator


@final
class _DummyLocaleAware(LocaleAwareInterface):
    """A service that remembers the last locale it was given."""

    def __init__(self, locale: str) -> None:
        self._locale = locale

    @override
    def set_locale(self, locale: str) -> None:
        self._locale = locale

    @override
    def get_locale(self) -> str:
        return self._locale


class _CallbackError(Exception):
    """Raised by a callback to prove the locale comes back anyway."""


def test_it_switches_every_service_to_the_locale() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])
    assert service.get_locale() == "en"
    assert switcher.get_locale() == "en"

    switcher.set_locale("fr")

    assert service.get_locale() == "fr"
    assert switcher.get_locale() == "fr"


def test_it_switches_for_a_callback_then_back() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])
    seen: list[tuple[str, str, str]] = []

    def callback(locale: str) -> str:
        seen.append((locale, service.get_locale(), switcher.get_locale()))
        return "done"

    result = switcher.run_with_locale("fr", callback)

    assert result == "done"
    assert seen == [("fr", "fr", "fr")]
    assert service.get_locale() == "en"
    assert switcher.get_locale() == "en"


def test_a_failing_callback_still_switches_back() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])
    switcher.set_locale("de")

    def callback(_locale: str) -> None:
        raise _CallbackError

    with pytest.raises(_CallbackError):
        switcher.run_with_locale("fr", callback)

    assert service.get_locale() == "de"
    assert switcher.get_locale() == "de"


@pytest.mark.anyio
async def test_it_switches_for_an_awaited_callback_then_back() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])

    async def callback(locale: str) -> str:
        await asyncio.sleep(0)
        return f"{locale}/{service.get_locale()}/{switcher.get_locale()}"

    assert await switcher.arun_with_locale("fr", callback) == "fr/fr/fr"
    assert service.get_locale() == "en"
    assert switcher.get_locale() == "en"


@pytest.mark.anyio
async def test_a_failing_awaited_callback_still_switches_back() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])

    async def callback(_locale: str) -> None:
        await asyncio.sleep(0)
        raise _CallbackError

    with pytest.raises(_CallbackError):
        await switcher.arun_with_locale("fr", callback)

    assert service.get_locale() == "en"
    assert switcher.get_locale() == "en"


@pytest.mark.anyio
async def test_reset_returns_to_the_default_locale() -> None:
    service = _DummyLocaleAware("en")
    switcher = LocaleSwitcher("en", [service])
    switcher.set_locale("fr")

    await switcher.reset()

    assert service.get_locale() == "en"
    assert switcher.get_locale() == "en"


@pytest.mark.anyio
async def test_two_tasks_each_switch_on_their_own() -> None:
    translator = Translator("en")
    switcher = LocaleSwitcher("en", [translator])
    seen: dict[str, tuple[str, str]] = {}

    async def switch_to(locale: str) -> None:
        async def callback(_locale: str) -> None:
            await asyncio.sleep(0)
            seen[locale] = (switcher.get_locale(), translator.get_locale())

        await switcher.arun_with_locale(locale, callback)

    async with asyncio.TaskGroup() as tasks:
        _ = tasks.create_task(switch_to("fr"))
        _ = tasks.create_task(switch_to("de"))

    assert seen == {"fr": ("fr", "fr"), "de": ("de", "de")}
    assert switcher.get_locale() == "en"
    assert translator.get_locale() == "en"


@pytest.mark.anyio
async def test_a_cancelled_task_switches_back() -> None:
    translator = Translator("en")
    switcher = LocaleSwitcher("en", [translator])
    started = asyncio.Event()
    after: list[tuple[str, str]] = []

    async def callback(_locale: str) -> None:
        started.set()
        _ = await asyncio.Event().wait()

    async def switch_to_fr() -> None:
        try:
            await switcher.arun_with_locale("fr", callback)
        finally:
            after.append((switcher.get_locale(), translator.get_locale()))

    task = asyncio.create_task(switch_to_fr())
    _ = await started.wait()
    _ = task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert after == [("en", "en")]


def test_the_locale_variable_is_declared_for_detachment() -> None:
    switcher = LocaleSwitcher("en", [])

    variable, fresh_value = switcher.detached_variable

    assert variable is switcher._locale
    assert fresh_value is None


def test_a_unit_of_work_begins_at_the_default_locale_and_ends_where_it_was() -> None:
    switcher = LocaleSwitcher("en", [])
    switcher.set_locale("fr")

    token = switcher.unit_began()

    assert switcher.get_locale() == "en"
    switcher.set_locale("de")
    switcher.unit_ended(token)
    assert switcher.get_locale() == "fr"


def test_a_unit_ended_in_another_context_is_quietly_skipped() -> None:
    switcher = LocaleSwitcher("en", [])

    token = contextvars.copy_context().run(switcher.unit_began)
    switcher.unit_ended(token)

    assert switcher.get_locale() == "en"


def test_it_is_locale_aware_resettable_and_a_unit_participant() -> None:
    switcher = LocaleSwitcher("en", [])

    assert isinstance(switcher, LocaleAwareInterface)
    assert isinstance(switcher, ResetInterface)
    assert isinstance(switcher, UnitParticipantInterface)
