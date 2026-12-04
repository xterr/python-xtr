"""The translator: catalogues loaded per locale, chained by fallback, cached as JSON."""

from __future__ import annotations

import json
import secrets
from base64 import b64encode
from contextlib import suppress
from contextvars import ContextVar
from hashlib import blake2b
from pathlib import Path
from typing import TYPE_CHECKING, cast, final, override

from xtr_service_contracts import UnitParticipantInterface
from xtr_translation_contracts import (
    LocaleAwareInterface,
    TranslatableInterface,
    TranslatorInterface,
)

from .assert_valid_locale import assert_valid_locale
from .exception import LogicError, NotFoundResourceError
from .formatter.intl_formatter_interface import IntlFormatterInterface
from .formatter.message_formatter import MessageFormatter
from .locale_fallback_provider import LocaleFallbackProvider
from .message_catalogue import MessageCatalogue
from .message_catalogue_interface import INTL_DOMAIN_SUFFIX
from .translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    import os
    from collections.abc import Mapping, Sequence
    from contextvars import Token

    from .formatter.message_formatter_interface import MessageFormatterInterface
    from .loader.loader_interface import LoaderInterface
    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["Translator"]

type _GlobalParameter = str | int | float | TranslatableInterface

# Base64 writes `/` and `+`, which file names and URLs read badly; both land on safe marks.
_HASH_SAFE = str.maketrans("/+", "._")


@final
class Translator(
    TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface, UnitParticipantInterface
):
    """Translates messages from the catalogues its loaders read.

    Each locale gets one catalogue, merged from every resource registered for it and chained
    to the catalogues of the locales it falls back through — its ever more general parents,
    then the configured fallback locales. The locale in use is context-local: two tasks
    serving two readers set it independently, and a unit of work starts back at the
    configured default. With a cache directory, each locale's catalogue is written out as
    JSON once built and read back instead of the loaders; in debug the cache is rebuilt as
    soon as a recorded file changes, in production it is trusted until it is deleted.

    Example:
        >>> translator = Translator("fr")
        >>> translator.add_loader("memory", ArrayLoader())
        >>> translator.set_fallback_locales(["en"])
        >>> translator.add_resource("memory", {"hello": "Bonjour"}, "fr")
        >>> translator.add_resource("memory", {"bye": "Bye"}, "en")
        >>> translator.trans("hello"), translator.trans("bye")
        ('Bonjour', 'Bye')
    """

    __slots__ = (
        "_cache_dir",
        "_cache_vary",
        "_catalogues",
        "_debug",
        "_default_locale",
        "_fallback_locales",
        "_fallback_provider",
        "_formatter",
        "_global_parameters",
        "_global_translated",
        "_intl_formatter",
        "_loaders",
        "_locale",
        "_resource_directories",
        "_resources",
        "_scanned",
        "detached_variable",
    )

    # The knobs the application sets, each with a working default.
    def __init__(  # noqa: PLR0913, PLR0917
        self,
        locale: str,
        formatter: MessageFormatterInterface | None = None,
        cache_dir: str | os.PathLike[str] | None = None,
        debug: bool = False,
        cache_vary: Mapping[str, object] | None = None,
        fallback_provider: LocaleFallbackProvider | None = None,
        resource_directories: Sequence[tuple[str | os.PathLike[str], Sequence[str]]] = (),
    ) -> None:
        """Create a translator whose locale defaults to ``locale``.

        Args:
            locale: The locale translated into when no call and no context names one.
            formatter: Writes parameters and plural forms into the translations. Defaults to
                a :class:`~xtr_translation.formatter.message_formatter.MessageFormatter`;
                a formatter without ``format_intl`` turns the ICU handling off.
            cache_dir: Where each locale's built catalogue is kept as JSON, or ``None`` to
                build from the loaders on every run.
            debug: Whether a cached catalogue is checked against its files' modification
                times. Off, the cache is trusted until it is deleted.
            cache_vary: Anything the cache file names must differ by besides the locale, such
                as the application environment.
            fallback_provider: Computes the fallback chain of a locale;
                :meth:`set_fallback_locales` replaces it with one ending in the locales given
                there.
            resource_directories: Ordered ``(directory, formats)`` pairs scanned the first
                time a catalogue is requested — never here. Each file named
                ``domain.locale.format``, with a format among that directory's, is registered
                as a resource; a later directory's file wins over an earlier one's. A missing
                directory is skipped.

        Raises:
            InvalidArgumentError: ``locale`` holds a character no locale is written with.
        """
        # One variable per translator: two translators follow two locales independently.
        self._locale: ContextVar[str | None] = ContextVar(
            "xtr_translation_translator_locale", default=None
        )
        #: What a fresh context must not inherit: handed to ``register_detached_variable``
        #: by whoever wires this translator into a container.
        self.detached_variable: tuple[ContextVar[str | None], None] = (self._locale, None)
        assert_valid_locale(locale)
        self._default_locale = locale
        self._formatter: MessageFormatterInterface = (
            MessageFormatter() if formatter is None else formatter
        )
        self._intl_formatter: IntlFormatterInterface | None = (
            self._formatter if isinstance(self._formatter, IntlFormatterInterface) else None
        )
        self._cache_dir = None if cache_dir is None else Path(cache_dir)
        self._debug = debug
        self._resource_directories: tuple[tuple[Path, tuple[str, ...]], ...] = tuple(
            (Path(directory), tuple(formats)) for directory, formats in resource_directories
        )
        self._cache_vary: dict[str, object] = dict(cache_vary or {})
        if self._resource_directories:
            self._cache_vary["resource_directories"] = [
                [str(directory), list(formats)] for directory, formats in self._resource_directories
            ]
        self._fallback_provider = (
            LocaleFallbackProvider() if fallback_provider is None else fallback_provider
        )
        self._fallback_locales: tuple[str, ...] = ()
        self._loaders: dict[str, LoaderInterface] = {}
        self._resources: dict[str, list[tuple[str, object, str]]] = {}
        self._catalogues: dict[str, MessageCatalogue] = {}
        self._global_parameters: dict[str, _GlobalParameter] = {}
        self._global_translated: dict[str, dict[str, object]] = {}
        self._scanned = not self._resource_directories

    def add_loader(
        self,
        format: str,  # noqa: A002 — the argument names the format, as every caller writes it.
        loader: LoaderInterface,
    ) -> None:
        """Make ``loader`` the one that reads every resource registered under ``format``."""
        self._loaders[format] = loader

    def add_resource(
        self,
        format: str,  # noqa: A002 — the argument names the format, as add_loader registered it.
        resource: object,
        locale: str,
        domain: str | None = None,
    ) -> None:
        """Register ``resource`` as translations of ``locale``, read when first needed.

        Args:
            format: The format a loader was — or will be — added under.
            resource: What that loader reads: a file path for a file format, the messages
                themselves for an in-memory one.
            locale: The locale the translations are written in; empty stands for ``en``.
            domain: The group of messages the resource fills, or ``None`` for the default.

        Raises:
            InvalidArgumentError: ``locale`` holds a character no locale is written with.
        """
        if domain is None:
            domain = "messages"
        assert_valid_locale(locale)
        if not locale:
            locale = "en"
        self._resources.setdefault(locale, []).append((format, resource, domain))
        if locale in self._fallback_locales:
            self._catalogues.clear()
        else:
            _ = self._catalogues.pop(locale, None)

    @override
    def set_locale(self, locale: str) -> None:
        """Make ``locale`` the current context's locale.

        Only this task and the tasks started from it see the change; the configured default
        and every other context stay as they were.

        Raises:
            InvalidArgumentError: ``locale`` holds a character no locale is written with.
        """
        assert_valid_locale(locale)
        _ = self._locale.set(locale)

    @override
    def get_locale(self) -> str:
        """Return the current context's locale, or the configured default."""
        return self._locale.get() or self._default_locale or "en"

    def set_fallback_locales(self, locales: Sequence[str]) -> None:
        """Make ``locales`` what every chain of fallbacks ends with, in order.

        Raises:
            InvalidArgumentError: One of ``locales`` holds a character no locale is written
                with.
        """
        fallback_locales = tuple(locales)
        if fallback_locales == self._fallback_locales:
            return
        self._fallback_provider = LocaleFallbackProvider(fallback_locales)
        self._fallback_locales = fallback_locales
        self._cache_vary["fallback_locales"] = list(fallback_locales)
        # The catalogues loaded so far have the old fallbacks chained to them.
        self._catalogues.clear()

    def get_fallback_locales(self) -> list[str]:
        """Return the locales every chain of fallbacks ends with."""
        return list(self._fallback_locales)

    def add_global_parameter(
        self,
        id: str,  # noqa: A002 — the placeholder's name, as it stands in the messages.
        value: _GlobalParameter,
    ) -> None:
        """Write ``value`` under ``id`` into every message, where a call names no own value.

        Args:
            id: The placeholder as the messages spell it, marks included.
            value: What it is replaced with; a translatable is translated in each message's
                locale first.
        """
        self._global_parameters[id] = value
        self._global_translated.clear()

    def get_global_parameters(self) -> dict[str, _GlobalParameter]:
        """Return the parameters written into every message, as they were added."""
        return dict(self._global_parameters)

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        if not id:
            return ""
        if domain is None:
            domain = "messages"
        catalogue: MessageCatalogueInterface = self.get_catalogue(locale)
        locale_in_use = catalogue.get_locale()
        while not catalogue.defines(id, domain):
            fallback = catalogue.get_fallback_catalogue()
            if fallback is None:
                break
            catalogue = fallback
            locale_in_use = catalogue.get_locale()
        resolved: dict[str, object] = {
            key: value.trans(self, locale_in_use)
            if isinstance(value, TranslatableInterface)
            else value
            for key, value in (parameters or {}).items()
        }
        global_parameters = self._global_parameters_for(locale_in_use)
        if global_parameters:
            resolved = {**global_parameters, **resolved}
        message = catalogue.get(id, domain)
        if self._intl_formatter is not None and (
            catalogue.defines(id, domain + INTL_DOMAIN_SUFFIX)
            or (len(domain) > len(INTL_DOMAIN_SUFFIX) and domain.endswith(INTL_DOMAIN_SUFFIX))
        ):
            return self._intl_formatter.format_intl(message, locale_in_use, resolved)
        return self._formatter.format(message, locale_in_use, resolved)

    @override
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        if not locale:
            locale = self.get_locale()
        else:
            assert_valid_locale(locale)
        if locale not in self._catalogues:
            self._load_catalogue(locale)
            catalogue = self._catalogues[locale]
            self._forget_unbacked()
            return catalogue
        return self._catalogues[locale]

    def _forget_unbacked(self) -> None:
        """Drop the catalogues of locales backed by nothing: no resource, no fallback, no default.

        Such a catalogue is only its fallbacks again, and the locale may come from a request:
        kept, a client naming locale after locale would grow this translator without end. It is
        rebuilt — cheaply, from the catalogues that are kept — each time it is asked for.
        """
        kept = {*self._resources, *self._fallback_locales, self._default_locale}
        for name in [name for name in self._catalogues if name not in kept]:
            del self._catalogues[name]
            _ = self._global_translated.pop(name, None)

    @override
    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        catalogues: list[MessageCatalogueInterface] = list(self._catalogues.values())
        return catalogues

    def warm_up(self, cache_dir: str | os.PathLike[str]) -> list[str]:
        """Build the catalogue of every locale with resources and cache each in ``cache_dir``.

        Args:
            cache_dir: Where the cache files go; it need not be this translator's own cache
                directory.

        Returns:
            The files written. A locale whose messages came from no file gets none: nothing
            could tell when those change, so no cache may claim to.
        """
        self._scan_resource_directories()
        base = Path(cache_dir)
        written: list[str] = []
        for locale in sorted(self._resources):
            _ = self.get_catalogue(locale)
            path = base / self._cache_file_name(locale)
            if _dump_cache_file(path, self._catalogues[locale]):
                written.append(str(path))
        return written

    @override
    def unit_began(self) -> object | None:
        """Start the new unit of work at the configured default locale."""
        return self._locale.set(None)

    @override
    def unit_ended(self, token: object | None) -> None:
        """Put back the locale of whatever the unit ran inside."""
        began = cast("Token[str | None]", token)
        # Refused when the unit ends in another context than it began in: that context never
        # held this unit's locale, so there is nothing to restore.
        with suppress(ValueError):
            self._locale.reset(began)

    def _global_parameters_for(self, locale: str) -> dict[str, object]:
        """Return the global parameters with their translatables rendered in ``locale``."""
        translated = self._global_translated.get(locale)
        if translated is None:
            # Memoized before the translatables render: a global parameter that is itself
            # translated reads the plain values rather than recursing into this build.
            building: dict[str, object] = dict(self._global_parameters)
            self._global_translated[locale] = building
            for key, value in self._global_parameters.items():
                if isinstance(value, TranslatableInterface):
                    building[key] = value.trans(self, locale)
            if locale not in self._catalogues:
                # A locale whose catalogue is not kept keeps no rendering either.
                _ = self._global_translated.pop(locale, None)
            translated = building
        return translated

    def _scan_resource_directories(self) -> None:
        """Register the catalogue files of the configured directories, once, on first use.

        Each directory is searched through its subdirectories, as the translation reader
        searches it, leaving hidden files and directories alone and never walking into a
        symbolic link to a directory; each directory's files come in name order, before those
        of its subdirectories.
        """
        if self._scanned:
            return
        self._scanned = True
        for directory, formats in self._resource_directories:
            if not directory.is_dir():
                continue
            for parent, subdirectories, names in directory.walk():
                subdirectories[:] = sorted(name for name in subdirectories if name[0] != ".")
                for name in sorted(names):
                    path = parent / name
                    if name[0] == "." or not path.is_file():
                        continue
                    match name.rsplit(".", 2):
                        case [domain, locale, format_name] if (
                            domain and locale and format_name in formats
                        ):
                            self.add_resource(format_name, path, locale, domain)
                        case _:
                            pass

    def _cache_file_name(self, locale: str) -> str:
        """Name the cache file of ``locale``, varying with everything the content does."""
        return f"catalogue.{locale}.{_cache_vary_hash(self._cache_vary)}.json"

    def _load_catalogue(self, locale: str) -> None:
        """Put ``locale``'s catalogue in place, from the cache where there is a fresh one."""
        self._scan_resource_directories()
        if self._cache_dir is None:
            self._initialize_catalogue(locale)
            return
        assert_valid_locale(locale)
        path = self._cache_dir / self._cache_file_name(locale)
        cached = _load_cache_file(path, locale, debug=self._debug)
        if cached is not None:
            self._catalogues[locale] = cached
            return
        self._initialize_catalogue(locale)
        # Only a locale with resources of its own is worth a file: any other is its fallbacks
        # again, and a request naming locale after locale must not fill the disk with them.
        if locale in self._resources:
            _ = _dump_cache_file(path, self._catalogues[locale])

    def _initialize_catalogue(self, locale: str) -> None:
        """Build ``locale``'s catalogue from the loaders and chain its fallbacks to it.

        Raises:
            InvalidArgumentError: ``locale`` holds a character no locale is written with.
            NotFoundResourceError: A resource cannot be found, and no fallback could answer
                for it.
            LogicError: A resource's format has no loader registered.
        """
        assert_valid_locale(locale)
        try:
            self._do_load_catalogue(locale)
        except NotFoundResourceError:
            if not self._fallback_provider.compute_fallback_locales(locale):
                raise
        self._load_fallback_catalogues(locale)

    def _do_load_catalogue(self, locale: str) -> None:
        """Merge every resource registered for ``locale`` into a new catalogue."""
        catalogue = MessageCatalogue(locale)
        self._catalogues[locale] = catalogue
        for format_name, resource, domain in self._resources.get(locale, []):
            loader = self._loaders.get(format_name)
            if loader is None:
                if isinstance(resource, str):
                    raise LogicError(
                        f'No loader is registered for the "{format_name}" format when '
                        f'loading the "{resource}" resource.'
                    )
                raise LogicError(f'No loader is registered for the "{format_name}" format.')
            catalogue.add_catalogue(loader.load(resource, locale, domain))

    def _load_fallback_catalogues(self, locale: str) -> None:
        """Chain a copy of each fallback locale's catalogue under ``locale``'s."""
        current = self._catalogues[locale]
        for fallback in self._fallback_provider.compute_fallback_locales(locale):
            if fallback not in self._catalogues:
                self._initialize_catalogue(fallback)
            loaded = self._catalogues[fallback]
            fallback_catalogue = MessageCatalogue(fallback, _all_messages(loaded))
            for resource in loaded.get_resources():
                fallback_catalogue.add_resource(resource)
            if not loaded.is_cacheable():
                # Messages read from no file stay unverifiable through the chain too.
                fallback_catalogue.add_resource(None)
            current.add_fallback_catalogue(fallback_catalogue)
            current = fallback_catalogue


def _cache_vary_hash(cache_vary: Mapping[str, object]) -> str:
    """Condense ``cache_vary`` into the seven filename-safe characters a cache file carries."""
    serialized = json.dumps(cache_vary, sort_keys=True, default=str, separators=(",", ":"))
    digest = blake2b(serialized.encode("utf-8"), digest_size=16).digest()
    return b64encode(digest).decode("ascii")[:7].translate(_HASH_SAFE)


def _all_messages(catalogue: MessageCatalogueInterface) -> dict[str, dict[str, str]]:
    """Return the catalogue's own messages by domain, ICU domains kept apart."""
    everything: dict[str, dict[str, str]] = {}
    for domain, messages in catalogue.all().items():
        icu_messages = catalogue.all(domain + INTL_DOMAIN_SUFFIX)
        if icu_messages:
            everything[domain + INTL_DOMAIN_SUFFIX] = icu_messages
        plain = {key: value for key, value in messages.items() if key not in icu_messages}
        if plain:
            everything[domain] = plain
    return everything


def _modified_at(resource: Path) -> int | None:
    """Return the file's modification time, or ``None`` when it cannot be read."""
    try:
        return resource.stat().st_mtime_ns
    except OSError:
        return None


def _dump_cache_file(path: Path, catalogue: MessageCatalogueInterface) -> bool:
    """Write ``catalogue`` and its fallback chain at ``path``, atomically.

    Returns:
        Whether a file was written. A catalogue holding messages read from no file gets
        none: nothing could tell when those change, so no cache may claim to. A file that
        vanished since it was read leaves the catalogue unwritten the same way.
    """
    if not catalogue.is_cacheable():
        return False
    resources: dict[str, int] = {}
    for resource in catalogue.get_resources():
        modified = _modified_at(resource)
        if modified is None:
            return False
        resources[str(resource)] = modified
    fallbacks: list[dict[str, object]] = []
    link = catalogue.get_fallback_catalogue()
    while link is not None:
        fallbacks.append({"locale": link.get_locale(), "messages": _all_messages(link)})
        link = link.get_fallback_catalogue()
    payload: dict[str, object] = {
        "locale": catalogue.get_locale(),
        "messages": _all_messages(catalogue),
        "fallbacks": fallbacks,
        "resources": resources,
    }
    # Written beside the destination and moved over it in one step: a reader never sees a
    # half-written file, and of two writers racing, each leaves a complete one. Created with
    # the permissions the process creates any file with, so a cache one user warms another
    # reads. A directory that cannot be written only costs the cache: the catalogue was built
    # already, and is translated from all the same.
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temporary.open("x", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
        _ = temporary.replace(path)
    except OSError:
        return False
    finally:
        with suppress(OSError):
            temporary.unlink(missing_ok=True)
    return True


def _load_cache_file(path: Path, locale: str, debug: bool) -> MessageCatalogue | None:
    """Read the catalogue cached at ``path``.

    Returns:
        The catalogue, with its fallback chain and resources restored — or ``None`` when
        there is no cache, it was damaged into something unreadable, it belongs to another
        locale, or ``debug`` is on and a recorded file changed or vanished. ``None`` means:
        build from the loaders and write the cache anew.
    """
    try:
        payload = cast("object", json.loads(path.read_text(encoding="utf-8")))
    except OSError, ValueError:
        return None
    entries = cast("dict[object, object]", payload) if isinstance(payload, dict) else {}
    messages = _parse_domains(entries.get("messages"))
    resources = _parse_resources(entries.get("resources"))
    fallbacks = _parse_fallbacks(entries.get("fallbacks"))
    if (
        entries.get("locale") != locale
        or messages is None
        or resources is None
        or fallbacks is None
        or (debug and not _resources_are_fresh(resources))
    ):
        return None
    catalogue = MessageCatalogue(locale, messages)
    current = catalogue
    try:
        for fallback_locale, fallback_messages in fallbacks:
            fallback_catalogue = MessageCatalogue(fallback_locale, fallback_messages)
            current.add_fallback_catalogue(fallback_catalogue)
            current = fallback_catalogue
    except LogicError:
        # A chain edited by hand into a circle is damage, not a mistake of the caller's.
        return None
    for resource in resources:
        catalogue.add_resource(Path(resource))
    return catalogue


def _resources_are_fresh(resources: Mapping[str, int]) -> bool:
    """Tell whether every recorded file still has the modification time recorded for it."""
    return all(_modified_at(Path(resource)) == modified for resource, modified in resources.items())


def _parse_domains(value: object) -> dict[str, dict[str, str]] | None:
    """Read messages keyed by domain then id out of a decoded cache, refusing other shapes."""
    if not isinstance(value, dict):
        return None
    domains: dict[str, dict[str, str]] = {}
    for domain, messages in cast("dict[object, object]", value).items():
        if not isinstance(domain, str) or not isinstance(messages, dict):
            return None
        translations: dict[str, str] = {}
        for message_id, text in cast("dict[object, object]", messages).items():
            if not isinstance(message_id, str) or not isinstance(text, str):
                return None
            translations[message_id] = text
        domains[domain] = translations
    return domains


def _parse_resources(value: object) -> dict[str, int] | None:
    """Read file paths and their modification times out of a decoded cache."""
    if not isinstance(value, dict):
        return None
    resources: dict[str, int] = {}
    for resource, modified in cast("dict[object, object]", value).items():
        if (
            not isinstance(resource, str)
            or not isinstance(modified, int)
            or isinstance(modified, bool)
        ):
            return None
        resources[resource] = modified
    return resources


def _parse_fallbacks(value: object) -> list[tuple[str, dict[str, dict[str, str]]]] | None:
    """Read the fallback chain — each locale with its messages — out of a decoded cache."""
    if not isinstance(value, list):
        return None
    fallbacks: list[tuple[str, dict[str, dict[str, str]]]] = []
    for entry in cast("list[object]", value):
        if not isinstance(entry, dict):
            return None
        fields = cast("dict[object, object]", entry)
        locale = fields.get("locale")
        messages = _parse_domains(fields.get("messages"))
        if not isinstance(locale, str) or messages is None:
            return None
        fallbacks.append((locale, messages))
    return fallbacks
