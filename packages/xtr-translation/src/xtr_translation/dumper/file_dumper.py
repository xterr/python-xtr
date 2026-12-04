"""What the dumpers writing one file per domain share."""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, override

from xtr_translation_contracts import replace_parameters

from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX

from .dumper_interface import DumperInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["FileDumper"]


class FileDumper(DumperInterface, metaclass=ABCMeta):
    """Writes each domain of a catalogue to a file of its own, under the ``path`` option.

    A format implements :meth:`format_catalogue` and :meth:`_get_extension`. The file of a domain
    is named after :meth:`set_relative_path_template`'s template, ``%domain%.%locale%.%extension%``
    by default, and missing directories on the way are created. A domain's ICU messages go to a
    file of their own, named after the domain with its ``+intl-icu`` suffix; the plain file is
    then written only when the domain has plain messages too.

    Options:
        path: The directory the files are written under (required).
    """

    __slots__: tuple[str, ...] = ("_relative_path_template",)

    def __init__(self) -> None:
        """Name files ``%domain%.%locale%.%extension%``."""
        self._relative_path_template: str = "%domain%.%locale%.%extension%"

    def set_relative_path_template(self, relative_path_template: str) -> None:
        """Name files after ``relative_path_template``, relative to the ``path`` option.

        Args:
            relative_path_template: The path of a file, where ``%domain%``, ``%locale%`` and
                ``%extension%`` stand for the domain, the catalogue's locale and the format's
                extension. It may name directories.
        """
        self._relative_path_template = relative_path_template

    @override
    def dump(
        self, messages: MessageCatalogueInterface, options: Mapping[str, object] | None = None
    ) -> None:
        directory = (options or {}).get("path")
        if not isinstance(directory, str | PathLike):
            msg = "The file dumper needs a path option."
            raise InvalidArgumentError(msg)
        base = Path(cast("str | PathLike[str]", directory))

        def write(domain: str) -> None:
            file = base / self._relative_path(domain, messages.get_locale())
            file.parent.mkdir(parents=True, exist_ok=True)
            content = self.format_catalogue(messages, domain, options)
            _ = file.write_text(content, encoding="utf-8", newline="")

        for domain in messages.get_domains():
            intl_domain = domain + INTL_DOMAIN_SUFFIX
            intl_messages = messages.all(intl_domain)
            if not intl_messages:
                write(domain)
                continue
            write(intl_domain)
            # Set the ICU messages aside so the plain file holds only the plain ones.
            messages.replace({}, intl_domain)
            try:
                if messages.all(domain):
                    write(domain)
            finally:
                messages.replace(intl_messages, intl_domain)

    @abstractmethod
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        """Return the messages of ``domain`` as the content of a file in this format.

        Args:
            messages: The catalogue to read the domain from.
            domain: The domain to write; one ending in ``+intl-icu`` holds only ICU messages.
            options: The options :meth:`dump` was given.
        """

    @abstractmethod
    def _get_extension(self) -> str:
        """Return the extension of the files this format writes, without its dot."""

    def _relative_path(self, domain: str, locale: str) -> str:
        return replace_parameters(
            self._relative_path_template,
            {"%domain%": domain, "%locale%": locale, "%extension%": self._get_extension()},
        )
