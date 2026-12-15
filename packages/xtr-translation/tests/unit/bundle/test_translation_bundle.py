"""The translation bundle builds and boots unconfigured, and wires a translator over the files."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

import pytest
from xtr_dependency_injection import Bundle, Kernel, as_bundle
from xtr_dependency_injection.testing import assert_zero_config
from xtr_http_kernel.bundle import HttpKernelBundle
from xtr_logging.bundle import LoggingBundle
from xtr_translation_contracts import TranslatorInterface

from tests.fixtures.app_translation_cached import CACHE_DIR_VARIABLE
from tests.support.built_command import command_tester
from xtr_translation import IdentityTranslator, LocaleSwitcher, LoggingTranslator, Translator
from xtr_translation.bundle import TranslationBundle, TranslationCacheWarmer
from xtr_translation.command import TranslationDebugCommand, TranslationLintCommand
from xtr_translation.provider import TranslationProviderCollection

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_it_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(TranslationBundle)


def _kernel(package: str) -> Kernel:
    return Kernel(package, env="test", bundles={TranslationBundle: {"all": True}})


async def test_the_application_files_are_translated_plain_and_icu() -> None:
    async with await _kernel("tests.fixtures.app_translation").boot() as booted:
        translator = await booted.container.get(TranslatorInterface)

        hello = translator.trans("hello", {"%name%": "Ana"}, locale="fr")
        apples = translator.trans("apples", {"count": 3}, locale="fr")
        fallback = translator.trans("goodbye", locale="fr")

    assert hello == "Bonjour Ana, bienvenue sur Bookshop"
    assert apples == "3 pommes"
    assert fallback == "Goodbye"


async def test_the_translator_follows_the_request_locale_default() -> None:
    kernel = Kernel(
        "tests.fixtures.app_translation_kernel",
        env="test",
        bundles={HttpKernelBundle: {"all": True}, TranslationBundle: {"all": True}},
    )
    async with await kernel.boot() as booted:
        translator = await booted.container.get(TranslatorInterface)
        switcher = await booted.container.get(LocaleSwitcher)

    assert translator.get_locale() == "ro"
    assert switcher.get_locale() == "ro"


async def test_disabled_it_returns_each_message_as_written() -> None:
    kernel = Kernel(
        "tests.fixtures.app_translation_disabled",
        env="test",
        bundles={TranslationBundle: {"all": True}},
    )
    async with await kernel.boot() as booted:
        translator = await booted.container.get(TranslatorInterface)

    assert isinstance(translator, IdentityTranslator)
    assert translator.trans("hello %name%", {"%name%": "Ana"}) == "hello Ana"


async def test_the_translator_is_a_unit_participant_and_its_locale_detached() -> None:
    async with await _kernel("tests.fixtures.app_translation").boot() as booted:
        translator = await booted.container.get(Translator)
        token = translator.unit_began()
        translator.set_locale("fr")
        translator.unit_ended(token)

        assert translator.get_locale() == "en"


def _shipping_kernel(shipped: Path) -> Kernel:
    """A kernel with a bundle whose French messages are in ``shipped``, wherever its code is."""
    (shipped / "translations").mkdir(parents=True)
    _ = (shipped / "translations" / "messages.fr.json").write_text('{"shipped": "Expédié"}')

    @as_bundle("shipping")
    class ShippingBundle(Bundle):
        @override
        def get_path(self) -> str:
            return str(shipped)

    return Kernel(
        "tests.fixtures.app_translation",
        env="test",
        bundles={TranslationBundle: {"all": True}, ShippingBundle: {"all": True}},
    )


async def test_a_bundle_translations_are_read_from_the_path_the_kernel_publishes(
    tmp_path: Path,
) -> None:
    # A directory name reading as a parameter reference: escaped neither too little nor twice.
    async with await _shipping_kernel(tmp_path / "%shipping%").boot() as booted:
        translator = await booted.container.get(TranslatorInterface)
        message = translator.trans("shipped", locale="fr")

    assert message == "Expédié"


async def test_the_debug_command_reads_a_bundle_from_the_path_the_kernel_publishes(
    tmp_path: Path,
) -> None:
    async with await _shipping_kernel(tmp_path / "%shipping%").boot() as booted:
        command = await booted.container.get(TranslationDebugCommand)

    tester = command_tester(command, "debug:translation")
    _ = await tester.execute(["fr", "shipping"])

    assert "Expédié" in tester.display, tester.display


async def test_the_lint_command_lints_the_application_files() -> None:
    async with await _kernel("tests.fixtures.app_translation").boot() as booted:
        command = await booted.container.get(TranslationLintCommand)

    tester = command_tester(command, "lint:translations")
    status = await tester.execute(["--locale", "fr", "--locale", "en"])

    assert status == 0, tester.display
    assert "[OK] All translations are valid." in tester.display


async def test_the_debug_command_compares_the_code_with_the_files() -> None:
    async with await _kernel("tests.fixtures.app_translation").boot() as booted:
        command = await booted.container.get(TranslationDebugCommand)

    tester = command_tester(command, "debug:translation")
    status = await tester.execute(["fr"])

    # Nothing in the fixture's code uses its messages: every one is unused.
    assert status != 0, tester.display
    assert "hello" in tester.display
    assert "unused" in tester.display


def _cached_kernel() -> Kernel:
    return Kernel(
        "tests.fixtures.app_translation_cached",
        env="test",
        bundles={LoggingBundle: {"all": True}, TranslationBundle: {"all": True}},
    )


async def test_booting_reads_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache_dir = tmp_path / "never" / "translations"
    monkeypatch.setenv(CACHE_DIR_VARIABLE, str(cache_dir))

    async with await _cached_kernel().boot():
        pass

    assert not cache_dir.parent.exists()


async def test_a_translation_caches_its_catalogue_and_a_foreign_cache_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CACHE_DIR_VARIABLE, str(tmp_path))
    stale = tmp_path / "catalogue.fr.0000000.json"
    _ = stale.write_text('{"broken": true', encoding="utf-8")

    async with await _cached_kernel().boot() as booted:
        translator = await booted.container.get(TranslatorInterface)
        hello = translator.trans("hello", locale="fr")

    assert hello == "Bonjour 42, bienvenue sur Goodbye"
    assert isinstance(translator, LoggingTranslator)
    assert len(_cached_locales(tmp_path)) == 2


async def test_the_warmer_and_the_providers_are_wired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CACHE_DIR_VARIABLE, str(tmp_path))

    async with await _cached_kernel().boot() as booted:
        warmer = await booted.container.get(TranslationCacheWarmer)
        providers = await booted.container.get(TranslationProviderCollection)
        await warmer.warm_up(tmp_path)

    assert warmer.is_optional()
    assert set(_cached_locales(tmp_path)) == {"en", "fr"}
    assert providers.keys() == ["null"]


def _cached_locales(cache_dir: Path) -> list[str]:
    """Return the locale of every catalogue file in ``cache_dir``, one per file."""
    return [path.name.split(".")[1] for path in cache_dir.glob("catalogue.*.json")]
