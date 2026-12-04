"""``translation:push``: the local translation files, sent to a provider."""

from __future__ import annotations

from collections.abc import Sequence
from typing import final

from xtr_console import ConsoleStyle, ExitCode, as_command, escape

from xtr_translation.provider import TranslationProviderCollection
from xtr_translation.reader import TranslationReaderInterface

from ._translation_helpers import (
    pick_provider,
    provider_domains,
    provider_label,
    read_local_translations,
)

__all__ = ["TranslationPushCommand"]


@as_command("translation:push")
@final
class TranslationPushCommand:
    """Pushes the local translations to a provider.

    A container builds it with the configured providers, the reader of translation files, the
    translation directories and the enabled locales.
    """

    __slots__ = ("_enabled_locales", "_provider_collection", "_reader", "_translation_paths")

    def __init__(
        self,
        provider_collection: TranslationProviderCollection,
        reader: TranslationReaderInterface,
        translation_paths: Sequence[str] = (),
        enabled_locales: Sequence[str] = (),
    ) -> None:
        """Push to the providers of ``provider_collection``.

        Args:
            provider_collection: The configured providers, by name.
            reader: What reads the files of a directory into a catalogue.
            translation_paths: The translation directories, a later one overriding an earlier.
            enabled_locales: The locales pushed when none is named.
        """
        self._provider_collection = provider_collection
        self._reader = reader
        self._translation_paths = tuple(translation_paths)
        self._enabled_locales = tuple(enabled_locales)

    async def __call__(  # noqa: PLR0913 -- one parameter per argument and option of the command
        self,
        io: ConsoleStyle,
        provider: str | None = None,
        *,
        force: bool = False,
        delete_missing: bool = False,
        domains: list[str] | None = None,
        locales: list[str] | None = None,
    ) -> int:
        """Push translations to a provider.

        Only new translations are pushed: those the provider already holds keep its text.
        [green]--force[/green] sends every local translation, overwriting the provider's, and
        [green]--delete-missing[/green] first removes from the provider what no local file holds:

          <script> translation:push remote --force --delete-missing --domains messages --locales en

        Translations of other domains and locales are left alone on the provider.

        Args:
            io: Where the command writes.
            provider: The provider to push to; the only one configured when left out
            force: Overwrite the provider's translations with the local ones
            delete_missing: Delete the provider's translations no local file holds
            domains: The domains to push; those configured for the provider, else every local one
            locales: The locales to push; the enabled locales by default
        """
        picked = pick_provider(self._provider_collection, provider, io)
        if picked is None:
            return ExitCode.INVALID
        pushed_locales = locales or list(self._enabled_locales)
        if not pushed_locales:
            name = provider or self._provider_collection.keys()[0]
            io.error(
                escape(
                    'Name the locales to push with --locales, or set "http_kernel.enabled_locales" '
                    f'or "translation.providers.{name}.locales".'
                )
            )
            return ExitCode.INVALID
        pushed_domains = domains or provider_domains(picked)

        # Read after the provider's domains are known, so only the domains it holds are pushed.
        local_translations = read_local_translations(
            self._reader, pushed_locales, pushed_domains, self._translation_paths
        )
        if not pushed_domains:
            pushed_domains = list(
                dict.fromkeys(
                    domain
                    for catalogue in local_translations.get_catalogues()
                    for domain in catalogue.get_domains()
                )
            )
        label = f'"{provider_label(picked)}"'
        scope = (
            f'(for "{", ".join(pushed_locales)}" locale(s), and '
            f'"{", ".join(pushed_domains)}" domain(s)).'
        )

        if force and not delete_missing:
            await picked.write(local_translations)
            io.success(escape(f"All local translations have been sent to {label} {scope}"))
            return ExitCode.SUCCESS

        provider_translations = await picked.read(pushed_domains, pushed_locales)
        if delete_missing:
            await picked.delete(provider_translations.diff(local_translations))
            io.success(escape(f"Missing translations on {label} have been deleted {scope}"))
            # Read again, so what was just deleted is not taken for a translation to keep.
            provider_translations = await picked.read(pushed_domains, pushed_locales)

        translations_to_write = local_translations.diff(provider_translations)
        if force:
            translations_to_write.add_bag(local_translations.intersect(provider_translations))
        await picked.write(translations_to_write)
        io.success(
            escape(
                f"{'All' if force else 'New'} local translations have been sent to {label} {scope}"
            )
        )
        return ExitCode.SUCCESS
