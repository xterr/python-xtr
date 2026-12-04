"""``translation:pull``: what a provider holds, written into the local translation files.

The upstream cases come first, against an in-memory provider instead of a mock: what the
provider holds is seeded, and the files are read back. Completion is not ported, the console
completing nothing. The rest pin the refusals and what a failing or cancelled provider leaves
on disk.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_console import ExitCode

from tests.support.built_command import command_tester
from tests.support.in_memory_provider import InMemoryProvider
from tests.support.translation_files import file_names, read_xliff, write_xliff, write_yaml
from xtr_translation.command.translation_pull_command import TranslationPullCommand
from xtr_translation.command.translation_push_command import TranslationPushCommand
from xtr_translation.dumper import XliffFileDumper, YamlFileDumper
from xtr_translation.exception import ProviderError
from xtr_translation.loader import XliffFileLoader, YamlFileLoader
from xtr_translation.provider import (
    FilteringProvider,
    NullProvider,
    ProviderInterface,
    TranslationProviderCollection,
)
from xtr_translation.reader import TranslationReader
from xtr_translation.writer import TranslationWriter

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path

    from xtr_console import CommandTester

    from xtr_translation.translator_bag import TranslatorBag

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
    default_locale: str = "en",
) -> TranslationPullCommand:
    writer = TranslationWriter()
    writer.add_dumper("xlf", XliffFileDumper())
    writer.add_dumper("yml", YamlFileDumper())
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    reader.add_loader("yml", YamlFileLoader())
    return TranslationPullCommand(
        TranslationProviderCollection(providers),
        writer,
        reader,
        default_locale,
        [str(translations)],
        locales,
    )


def _tester(
    provider: ProviderInterface,
    translations: Path,
    locales: Sequence[str] = ("en",),
    domains: Sequence[str] = ("messages",),
    default_locale: str = "en",
) -> CommandTester:
    """Return a tester of the command pulling from ``provider``, configured as ``remote``."""
    filtering = FilteringProvider(provider, locales, domains)
    return command_tester(
        _command({"remote": filtering}, translations, locales, default_locale), "translation:pull"
    )


def _remote(messages: dict[str, dict[str, dict[str, str]]]) -> InMemoryProvider:
    provider = InMemoryProvider()
    provider.messages = messages
    return provider


async def test_pull_new_xlf12_messages(translations: Path) -> None:
    en = write_xliff(translations)
    en_icu = write_xliff(
        translations, {"say_hello": "Welcome, {firstname}!"}, "en", "messages+intl-icu.%locale%.xlf"
    )
    fr = write_xliff(translations, {"note": "NOTE"}, "fr")
    fr_icu = write_xliff(
        translations, {"say_hello": "Bonjour, {firstname}!"}, "fr", "messages+intl-icu.%locale%.xlf"
    )
    provider = _remote(
        {
            "en": {
                "messages": {"note": "NOTE", "new.foo": "newFoo"},
                "messages+intl-icu": {"say_hello": "Welcome, {firstname}!"},
            },
            "fr": {
                "messages": {"note": "NOTE", "new.foo": "nouveauFoo"},
                "messages+intl-icu": {"say_hello": "Bonjour, {firstname}!"},
            },
        }
    )
    tester = _tester(provider, translations, ["en", "fr"], ["messages", "messages+intl-icu"])

    code = await tester.execute(
        [
            "--locales",
            "en",
            "--locales",
            "fr",
            "--domains",
            "messages",
            "--domains",
            "messages+intl-icu",
        ]
    )

    assert code == ExitCode.SUCCESS
    assert (
        '[OK] New translations from "memory" have been written locally (for "en, fr" locale(s), '
        'and "messages, messages+intl-icu"'
    ) in " ".join(tester.display.split())
    assert read_xliff(en) == {"new.foo": "newFoo", "note": "NOTE"}
    assert read_xliff(fr, "fr") == {"new.foo": "nouveauFoo", "note": "NOTE"}
    assert read_xliff(en_icu) == {"say_hello": "Welcome, {firstname}!"}
    assert read_xliff(fr_icu, "fr") == {"say_hello": "Bonjour, {firstname}!"}


async def test_pull_new_xlf20_messages(translations: Path) -> None:
    en = write_xliff(translations, version="2.0")
    fr = write_xliff(translations, {"note": "NOTE"}, "fr", version="2.0")
    provider = _remote(
        {
            "en": {"messages": {"note": "NOTE", "new.foo": "newFoo"}},
            "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en", "fr"])

    code = await tester.execute(["--locales", "en", "--locales", "fr", "--format", "xlf20"])

    assert code == ExitCode.SUCCESS
    assert 'version="2.0"' in en.read_text()
    assert read_xliff(en) == {"new.foo": "newFoo", "note": "NOTE"}
    assert read_xliff(fr, "fr") == {"new.foo": "nouveauFoo", "note": "NOTE"}


async def test_pull_new_yaml_messages_as_inlined(translations: Path) -> None:
    en = write_yaml(translations, {"note": "NOTE"}, "en")
    fr = write_yaml(translations, {"note": "NOTE"}, "fr")
    provider = _remote(
        {
            "en": {"messages": {"note": "NOTE", "new.foo": "newFoo"}},
            "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en", "fr"])

    code = await tester.execute(["--locales", "en", "--locales", "fr", "--format", "yml"])

    assert code == ExitCode.SUCCESS
    assert en.read_text() == "new.foo: newFoo\nnote: NOTE\n"
    assert fr.read_text() == "new.foo: nouveauFoo\nnote: NOTE\n"


async def test_pull_new_yaml_messages_as_tree(translations: Path) -> None:
    en = write_yaml(translations, {"note": "NOTE"}, "en")
    fr = write_yaml(translations, {"note": "NOTE"}, "fr")
    provider = _remote(
        {
            "en": {"messages": {"note": "NOTE", "new.foo": "newFoo"}},
            "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en", "fr"])

    code = await tester.execute(
        ["--locales", "en", "--locales", "fr", "--format", "yml", "--as-tree", "10"]
    )

    assert code == ExitCode.SUCCESS
    assert en.read_text() == "new:\n    foo: newFoo\nnote: NOTE\n"
    assert fr.read_text() == "new:\n    foo: nouveauFoo\nnote: NOTE\n"


async def test_pull_force_messages(translations: Path) -> None:
    messages_en = write_xliff(translations, {"note": "NOTE"}, "en")
    messages_fr = write_xliff(translations, {"note": "NOTE"}, "fr")
    validators_en = write_xliff(
        translations, {"foo.error": "Wrong value"}, "en", "validators.%locale%.xlf"
    )
    validators_fr = write_xliff(
        translations, {"foo.error": "Valeur erronée"}, "fr", "validators.%locale%.xlf"
    )
    provider = _remote(
        {
            "en": {
                "messages": {"note": "UPDATED NOTE", "new.foo": "newFoo"},
                "validators": {"foo.error": "Bad value", "bar.error": "Bar error"},
            },
            "fr": {
                "messages": {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"},
                "validators": {"foo.error": "Valeur invalide", "bar.error": "Bar erreur"},
            },
        }
    )
    tester = _tester(provider, translations, ["en", "fr"], ["messages", "validators"])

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
        '[OK] Local translations have been updated from "memory" (for "en, fr" locale(s), and '
        '"messages, validators" domain(s)).'
    ) in " ".join(tester.display.split())
    assert read_xliff(messages_en) == {"note": "UPDATED NOTE", "new.foo": "newFoo"}
    assert read_xliff(messages_fr, "fr") == {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"}
    assert XliffFileLoader().load(validators_en, "en", "validators").all("validators") == {
        "foo.error": "Bad value",
        "bar.error": "Bar error",
    }
    assert XliffFileLoader().load(validators_fr, "fr", "validators").all("validators") == {
        "foo.error": "Valeur invalide",
        "bar.error": "Bar erreur",
    }


async def test_pull_force_intl_icu_messages(translations: Path) -> None:
    en = write_xliff(translations, {"note": "NOTE"}, "en", "messages+intl-icu.%locale%.xlf")
    fr = write_xliff(translations, {"note": "NOTE"}, "fr", "messages+intl-icu.%locale%.xlf")
    provider = _remote(
        {
            "en": {"messages": {"note": "UPDATED NOTE", "new.foo": "newFoo"}},
            "fr": {"messages": {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en", "fr"])

    code = await tester.execute(["--locales", "en", "--locales", "fr", "--force", "--intl-icu"])

    assert code == ExitCode.SUCCESS
    assert read_xliff(en) == {"note": "UPDATED NOTE", "new.foo": "newFoo"}
    assert read_xliff(fr, "fr") == {"note": "NOTE MISE À JOUR", "new.foo": "nouveauFoo"}
    assert not (translations / "messages.en.xlf").exists()


async def test_intl_icu_without_force_is_noted_and_ignored(translations: Path) -> None:
    tester = _tester(_remote({}), translations)

    code = await tester.execute(["--intl-icu"])

    assert code == ExitCode.SUCCESS
    assert "--intl-icu option only has an effect when used with --force" in " ".join(
        tester.display.split()
    )


async def test_pull_messages_with_default_locale(translations: Path) -> None:
    fr = write_xliff(translations, {"note": "NOTE"}, "fr")
    en = write_xliff(translations)
    provider = _remote(
        {
            "fr": {"messages": {"note": "NOTE", "new.foo": "nouveauFoo"}},
            "en": {"messages": {"note": "NOTE", "new.foo": "newFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en", "fr"], default_locale="fr")

    code = await tester.execute(["--locales", "en", "--locales", "fr"])

    assert code == ExitCode.SUCCESS
    assert 'source-language="fr" target-language="en"' in en.read_text()
    assert 'source-language="fr" target-language="fr"' in fr.read_text()
    assert read_xliff(en) == {"new.foo": "newFoo", "note": "NOTE"}


async def test_pull_messages_multiple_domains(translations: Path) -> None:
    messages = write_xliff(translations)
    domain = write_xliff(translations, {"note": "NOTE"}, "en", "domain.%locale%.xlf")
    provider = _remote(
        {
            "en": {"messages": {"new.foo": "newFoo"}, "domain": {"new.foo": "newFoo"}},
        }
    )
    tester = _tester(provider, translations, ["en"], ["messages", "domain"])

    code = await tester.execute(["--locales", "en", "--domains", "messages", "--domains", "domain"])

    assert code == ExitCode.SUCCESS
    assert (
        '[OK] New translations from "memory" have been written locally (for "en" locale(s), and '
        '"messages, domain" domain(s)).'
    ) in " ".join(tester.display.split())
    assert read_xliff(messages) == {"new.foo": "newFoo", "note": "NOTE"}
    assert XliffFileLoader().load(domain, "en", "domain").all("domain") == {
        "new.foo": "newFoo",
        "note": "NOTE",
    }


async def test_the_provider_domains_are_pulled_when_none_is_named(translations: Path) -> None:
    provider = _remote({"en": {"messages": {"a": "A"}, "other": {"o": "O"}}})
    tester = _tester(provider, translations, ["en"], ["other"])

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert not (translations / "messages.en.xlf").exists()
    assert XliffFileLoader().load(translations / "other.en.xlf", "en", "other").all("other") == {
        "o": "O"
    }


async def test_the_only_provider_is_pulled_from_when_none_is_named(translations: Path) -> None:
    tester = _tester(_remote({"en": {"messages": {"a": "A"}}}), translations)

    code = await tester.execute([])

    assert code == ExitCode.SUCCESS
    assert read_xliff(translations / "messages.en.xlf") == {"a": "A"}


async def test_what_was_pushed_is_pulled_back(translations: Path, tmp_path: Path) -> None:
    provider = InMemoryProvider()
    remote = {"remote": FilteringProvider(provider, ["en", "fr"])}
    _ = write_xliff(translations, {"a": "A", "b": "B"})
    _ = write_xliff(translations, {"a": "À"}, "fr")
    _ = write_xliff(translations, {"n": "{n} items"}, "en", "messages+intl-icu.%locale%.xlf")
    reader = TranslationReader()
    reader.add_loader("xlf", XliffFileLoader())
    push = TranslationPushCommand(
        TranslationProviderCollection(remote), reader, [str(translations)], ["en", "fr"]
    )
    pulled = tmp_path / "pulled"

    pushed = await command_tester(push, "translation:push").execute(["--force"])
    pull = command_tester(_command(remote, pulled, ["en", "fr"]), "translation:pull")
    code = await pull.execute(["--force", "--domains", "messages"])

    assert (pushed, code) == (ExitCode.SUCCESS, ExitCode.SUCCESS)
    assert file_names(pulled) == file_names(translations)
    for name in file_names(translations):
        locale = name.split(".")[1]
        assert read_xliff(pulled / name, locale) == read_xliff(translations / name, locale)


async def test_an_unknown_provider_is_refused_naming_those_configured(translations: Path) -> None:
    tester = command_tester(
        _command({"remote": NullProvider(), "other": NullProvider()}, translations),
        "translation:pull",
    )

    code = await tester.execute(["missing"])

    assert code == ExitCode.INVALID
    assert 'Provider "missing" not found. Available: "[remote,other]".' in " ".join(
        tester.display.split()
    )


async def test_without_a_provider_named_among_several_it_is_refused(translations: Path) -> None:
    tester = command_tester(
        _command({"remote": NullProvider(), "other": NullProvider()}, translations),
        "translation:pull",
    )

    code = await tester.execute([])

    assert code == ExitCode.INVALID
    assert 'Name the provider to use. Available: "[remote,other]".' in " ".join(
        tester.display.split()
    )


async def test_without_any_locale_it_is_refused(translations: Path) -> None:
    tester = command_tester(
        _command({"remote": NullProvider()}, translations, ()), "translation:pull"
    )

    code = await tester.execute([])

    assert code == ExitCode.INVALID
    assert '"http_kernel.enabled_locales"' in tester.display


async def test_without_a_translation_path_it_is_refused() -> None:
    command = TranslationPullCommand(
        TranslationProviderCollection({"remote": NullProvider()}),
        TranslationWriter(),
        TranslationReader(),
        "en",
        (),
        ("en",),
    )
    tester = command_tester(command, "translation:pull")

    code = await tester.execute([])

    assert code == ExitCode.INVALID
    assert '"translation.default_path"' in tester.display


@final
class _FailingRead(InMemoryProvider):
    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        raise ProviderError("The service is down.")


@final
class _HangingRead(InMemoryProvider):
    __slots__: tuple[str, ...] = ("reading",)

    def __init__(self) -> None:
        super().__init__()
        self.reading = asyncio.Event()

    @override
    async def read(self, domains: Sequence[str], locales: Sequence[str]) -> TranslatorBag:
        _ = self.reading.set()
        _ = await asyncio.Event().wait()
        raise AssertionError  # pragma: no cover -- the wait above never ends


async def test_a_failing_provider_leaves_the_local_files_untouched(translations: Path) -> None:
    en = write_xliff(translations)
    before = en.read_bytes()
    tester = _tester(_FailingRead(), translations)

    with pytest.raises(ProviderError, match="The service is down"):
        _ = await tester.execute(["--force"])

    assert en.read_bytes() == before
    assert file_names(translations) == ["messages.en.xlf"]


async def test_a_pull_cancelled_while_reading_writes_nothing(translations: Path) -> None:
    en = write_xliff(translations)
    before = en.read_bytes()
    provider = _HangingRead()
    tester = _tester(provider, translations)

    run = asyncio.ensure_future(tester.execute(["--force"]))
    _ = await provider.reading.wait()
    _ = run.cancel()

    with pytest.raises(asyncio.CancelledError):
        await run
    assert en.read_bytes() == before
