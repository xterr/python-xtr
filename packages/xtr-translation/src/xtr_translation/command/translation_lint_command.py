"""``lint:translations``: every message of every locale formatted once, the broken ones listed."""

from __future__ import annotations

from typing import final

from xtr_console import ConsoleStyle, ExitCode, as_command, escape
from xtr_translation_contracts import TranslatorInterface

from xtr_translation.exception import InvalidArgumentError, TranslationError
from xtr_translation.translator_bag_interface import TranslatorBagInterface

__all__ = ["TranslationLintCommand"]


@as_command("lint:translations")
@final
class TranslationLintCommand:
    """Lints the translations of each locale and reports the messages that cannot be formatted.

    Each message is translated once, with no parameter: a message whose format cannot be read —
    an ICU message missing its ``other`` case, a brace left open — is reported with the error
    the translator raised.
    """

    __slots__ = ("_catalogues", "_enabled_locales", "_translator")

    def __init__(
        self, translator: TranslatorInterface, enabled_locales: tuple[str, ...] = ()
    ) -> None:
        """Lint what ``translator`` holds for ``enabled_locales``, unless asked for others.

        Args:
            translator: The translator formatting the messages; it must hand out its catalogues
                too.
            enabled_locales: The locales linted when none is asked for; empty ones are left out.

        Raises:
            InvalidArgumentError: If ``translator`` hands out no catalogue.
        """
        if not isinstance(translator, TranslatorBagInterface):
            raise InvalidArgumentError(
                f'The translator "{type(translator).__name__}" has no catalogues to lint: it must '
                "also implement TranslatorBagInterface."
            )
        self._translator = translator
        self._catalogues: TranslatorBagInterface = translator
        self._enabled_locales = tuple(locale for locale in enabled_locales if locale)

    def __call__(self, io: ConsoleStyle, *, locale: list[str] | None = None) -> int:
        """Lint translations files syntax and outputs encountered errors.

        The [green]lint:translations[/green] command lints translations.

        Args:
            io: Where the command writes.
            locale: Specify the locales to lint; the enabled locales by default.
        """
        errors: dict[str, dict[str, dict[str, TranslationError]]] = {}
        domains_by_locale: dict[str, list[str]] = {}
        for one in self._enabled_locales if locale is None else locale:
            catalogue = self._catalogues.get_catalogue(one)
            domains_by_locale[one] = catalogue.get_domains()
            for domain in domains_by_locale[one]:
                for message_id in catalogue.all(domain):
                    try:
                        _ = self._translator.trans(message_id, {}, domain, catalogue.get_locale())
                    except TranslationError as error:
                        errors.setdefault(one, {}).setdefault(domain, {})[message_id] = error

        if not domains_by_locale:
            io.error("No translation files were found.")
            return ExitCode.SUCCESS

        io.table(
            ["Locale", "Domains", "Valid?"],
            [
                [
                    escape(one),
                    ", ".join(escape(domain) for domain in domains),
                    "[red]No[/red]" if one in errors else "[green]Yes[/green]",
                ]
                for one, domains in domains_by_locale.items()
            ],
        )
        if not errors:
            io.success("All translations are valid.")
            return ExitCode.SUCCESS

        for one, by_domain in errors.items():
            for domain, by_id in by_domain.items():
                io.section(f'Errors for locale "{escape(one)}" and domain "{escape(domain)}"')
                for message_id, error in by_id.items():
                    io.text(f'Translation key "{escape(message_id)}" is invalid:')
                    io.error(escape(str(error)))
        return ExitCode.FAILURE
