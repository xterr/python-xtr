"""``translation:push``: the local translation files, sent to a provider.

The upstream cases come first, against an in-memory provider instead of a mock: what it holds
afterwards is what the push sent. Completion is not ported, the console completing nothing.
The rest pin the refusals and what a failing or cancelled provider leaves behind.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from tests.support.in_memory_provider import InMemoryProvider
from tests.support.translation_files import file_names, write_xliff
from xtr_translation.command.translation_push_command import TranslationPushCommand
from xtr_translation.exception import ProviderError
from xtr_translation.loader import XliffFileLoader
from xtr_translation.provider import (
    FilteringProvider,
    NullProvider,
    ProviderInterface,
    TranslationProviderCollection,
)
from xtr_translation.reader import TranslationReader

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from xtr_console import CommandTester

    from xtr_translation.translator_bag_interface import TranslatorBagInterface

pytestmark = pytest.mark.anyio


@pytest.fixture
def translations(tmp_path: Path) -> Path:
    directory = tmp_path / "translations"
    directory.mkdir()
    return directory


def _command(
    providers: Mapping[str, ProviderInterface],
    translations: Path,
    locales: Sequence[str] = ("en",),
) -> TranslationPushCommand:
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    return TranslationPushCommand(
        TranslationProviderCollection(providers), reader, [str(translations)], locales
    )


def _tester(
    provider: ProviderInterface,
    translations: Path,
    locales: Sequence[str] = ("en", "fr"),
    domains: Sequence[str] = ("messages",),
) -> CommandTester:
    """Return a tester of the command pushing to ``provider``, configured as ``remote``."""
    filtering = FilteringProvider(provider, locales, domains)
    return command_tester(
        _command({"remote": filtering}, translations, locales), "translation:push"
    )


def _remote(messages: dict[str, dict[str, dict[str, str]]]) -> InMemoryProvider:
    provider = InMemoryProvider()
    provider.messages = messages
    return provider


def _flat(display: str) -> str:
    return " ".join(display.split())


async def test_push_new_messages(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"note": "NOTE"}}, "fr": {"messages": {"note": "NOTE"}}})
    _ = write_xliff(translations, {"note": "NOTE", "new.foo": "newFoo"})
    _ = write_xliff(translations, {"note": "NOTE", "new.foo": "nouveauFoo"}, "fr")
    tester = _tester(provider, translations)

    code = await tester.execute(["--locales", "en", "--locales", "fr", "--domains", "messages"])

    assert code == ExitCode.SUCCESS
    assert (
        '[OK] New local translations have been sent to "memory" (for "en, fr" locale(s), and '
        '"messages" domain(s)).'
    ) in _flat(tester.display)
    assert provider.messages == {
        "en": {"messages": {"note": "NOTE", "new.foo": "newFoo"}},
        "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFoo"}},
    }


async def test_push_new_intl_icu_messages(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"note": "NOTE"}}, "fr": {"messages": {"note": "NOTE"}}})
    _ = write_xliff(
        translations,
        {"note": "NOTE", "new.foo": "newFooIntlIcu"},
        "en",
        "messages+intl-icu.%locale%.xlf",
    )
    _ = write_xliff(
        translations,
        {"note": "NOTE", "new.foo": "nouveauFooIntlIcu"},
        "fr",
        "messages+intl-icu.%locale%.xlf",
    )
    tester = _tester(provider, translations)

    code = await tester.execute(["--locales", "en", "--locales", "fr", "--domains", "messages"])

    assert code == ExitCode.SUCCESS
    # Only the new message is sent, under its domain's bare name, as a bag's difference lists it.
    assert provider.messages == {
        "en": {"messages": {"note": "NOTE", "new.foo": "newFooIntlIcu"}},
        "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFooIntlIcu"}},
    }


async def test_push_force_messages(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"note": "NOTE", "remote.only": "R"}}})
    _ = write_xliff(translations, {"note": "NOTE UPDATED", "new.foo": "newFoo"}, "en")
    _ = write_xliff(translations, {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"}, "fr")
    _ = write_xliff(
        translations,
        {"foo.error": "Wrong value", "bar.success": "Form valid!"},
        "en",
        "validators.%locale%.xlf",
    )
    _ = write_xliff(
        translations,
        {"foo.error": "Valeur erronée", "bar.success": "Formulaire valide !"},
        "fr",
        "validators.%locale%.xlf",
    )
    tester = _tester(provider, translations, domains=("messages", "validators"))

    code = await tester.execute(
        [
            "--locales",
            "en",
            "--locales",
            "fr",
            "--domains",
            "messages",
            "--domains",
            "validators",
            "--force",
        ]
    )

    assert code == ExitCode.SUCCESS
    assert (
        '[OK] All local translations have been sent to "memory" (for "en, fr" locale(s), and '
        '"messages, validators" domain(s)).'
    ) in _flat(tester.display)
    assert provider.messages == {
        "en": {
            "messages": {"note": "NOTE UPDATED", "remote.only": "R", "new.foo": "newFoo"},
            "validators": {"foo.error": "Wrong value", "bar.success": "Form valid!"},
        },
        "fr": {
            "messages": {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"},
            "validators": {"foo.error": "Valeur erronée", "bar.success": "Formulaire valide !"},
        },
    }


async def test_delete_missing_messages(translations: Path) -> None:
    provider = _remote(
        {
            "en": {"messages": {"note": "NOTE", "obsolete.foo": "obsoleteFoo"}},
            "fr": {"messages": {"note": "NOTE", "obsolete.foo": "obsolèteFoo"}},
        }
    )
    _ = write_xliff(translations)
    _ = write_xliff(translations, {"note": "NOTE"}, "fr")
    tester = _tester(provider, translations)

    code = await tester.execute(
        ["--locales", "en", "--locales", "fr", "--domains", "messages", "--delete-missing"]
    )

    assert code == ExitCode.SUCCESS
    display = _flat(tester.display)
    assert (
        '[OK] Missing translations on "memory" have been deleted (for "en, fr" locale(s), and '
        '"messages" domain(s)).'
    ) in display
    assert '[OK] New local translations have been sent to "memory"' in display
    assert provider.messages == {
        "en": {"messages": {"note": "NOTE"}},
        "fr": {"messages": {"note": "NOTE"}},
    }


async def test_push_force_and_delete_missing_messages(translations: Path) -> None:
    provider = _remote(
        {
            "en": {"messages": {"note": "NOTE", "obsolete.foo": "obsoleteFoo"}},
            "fr": {"messages": {"note": "NOTE", "obsolete.foo": "obsolèteFoo"}},
        }
    )
    _ = write_xliff(translations, {"note": "NOTE UPDATED", "note2": "NOTE 2"})
    _ = write_xliff(translations, {"note": "NOTE MISE À JOUR", "note2": "NOTE 2"}, "fr")
    tester = _tester(provider, translations)

    code = await tester.execute(
        [
            "--locales",
            "en",
            "--locales",
            "fr",
            "--domains",
            "messages",
            "--force",
            "--delete-missing",
        ]
    )

    assert code == ExitCode.SUCCESS
    display = _flat(tester.display)
    assert '[OK] Missing translations on "memory" have been deleted' in display
    assert '[OK] All local translations have been sent to "memory"' in display
    assert provider.messages == {
        "en": {"messages": {"note": "NOTE UPDATED", "note2": "NOTE 2"}},
        "fr": {"messages": {"note": "NOTE MISE À JOUR", "note2": "NOTE 2"}},
    }


async def test_push_with_provider_domains(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"note": "NOTE"}}, "fr": {"messages": {"note": "NOTE"}}})
    _ = write_xliff(translations, {"note": "NOTE", "new.foo": "newFoo"})
    _ = write_xliff(translations, {"note": "NOTE", "new.foo": "nouveauFoo"}, "fr")
    _ = write_xliff(
        translations,
        {"foo.error": "Valeur erronée", "bar.success": "Formulaire valide !"},
        "fr",
        "validators.%locale%.xlf",
    )
    tester = _tester(provider, translations, domains=())

    code = await tester.execute(["--locales", "en", "--locales", "fr"])

    assert code == ExitCode.SUCCESS
    assert (
        '[OK] New local translations have been sent to "memory" (for "en, fr" locale(s), and '
        '"messages, validators" domain(s)).'
    ) in _flat(tester.display)
    assert provider.messages["fr"]["validators"] == {
        "foo.error": "Valeur erronée",
        "bar.success": "Formulaire valide !",
    }


async def test_the_enabled_locales_are_pushed_when_none_is_named(translations: Path) -> None:
    provider = _remote({})
    _ = write_xliff(translations, {"a": "A"}, "fr")
    tester = _tester(provider, translations, locales=("fr",))

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert provider.messages == {"fr": {"messages": {"a": "A"}}}


async def test_nothing_local_and_no_domain_pushes_nothing(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"a": "A"}}})
    tester = _tester(provider, translations, domains=())

    code = await tester.execute(["--delete-missing"])

    assert code == ExitCode.SUCCESS
    assert provider.messages == {"en": {"messages": {"a": "A"}}}


async def test_an_unknown_provider_is_refused_naming_those_configured(translations: Path) -> None:
    tester = command_tester(
        _command({"remote": NullProvider(), "other": NullProvider()}, translations),
        "translation:push",
    )

    code = await tester.execute(["missing"])

    assert code == ExitCode.INVALID
    assert 'Provider "missing" not found. Available: "[remote,other]".' in _flat(tester.display)


async def test_without_any_locale_it_is_refused_naming_the_settings(translations: Path) -> None:
    tester = command_tester(
        _command({"remote": NullProvider()}, translations, ()), "translation:push"
    )

    code = await tester.execute([])

    assert code == ExitCode.INVALID
    display = _flat(tester.display)
    assert '"http_kernel.enabled_locales"' in display
    assert '"translation.providers.remote.locales"' in display


@final
class _FailingWrite(InMemoryProvider):
    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        raise ProviderError("The service refused the upload.")


@final
class _HangingWrite(InMemoryProvider):
    __slots__: tuple[str, ...] = ("writing",)

    def __init__(self) -> None:
        super().__init__()
        self.writing = asyncio.Event()

    @override
    async def write(self, translator_bag: TranslatorBagInterface) -> None:
        _ = self.writing.set()
        _ = await asyncio.Event().wait()


async def test_a_provider_failing_after_the_deletion_stops_the_push(translations: Path) -> None:
    provider = _FailingWrite()
    provider.messages = {"en": {"messages": {"note": "NOTE", "obsolete": "O"}}}
    local = write_xliff(translations, {"note": "NOTE", "new": "N"})
    before = local.read_bytes()
    tester = _tester(provider, translations, locales=("en",))

    with pytest.raises(ProviderError, match="refused the upload"):
        _ = await tester.execute(["--force", "--delete-missing"])

    assert provider.messages == {"en": {"messages": {"note": "NOTE"}}}
    assert local.read_bytes() == before
    assert file_names(translations) == ["messages.en.xlf"]


async def test_a_push_cancelled_while_writing_ends_cancelled(translations: Path) -> None:
    provider = _HangingWrite()
    local = write_xliff(translations, {"a": "A"})
    before = local.read_bytes()
    tester = _tester(provider, translations, locales=("en",))

    run = asyncio.ensure_future(tester.execute(["--force"]))
    _ = await provider.writing.wait()
    _ = run.cancel()

    with pytest.raises(asyncio.CancelledError):
        await run
    assert provider.messages == {}
    assert local.read_bytes() == before
