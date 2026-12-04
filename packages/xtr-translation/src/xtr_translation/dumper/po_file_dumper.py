"""Translations written as a gettext PO file."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.metadata_aware_interface import MetadataAwareInterface

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["PoFileDumper"]

_ONLY_PIPES = re.compile(r"\|++")

# One form per match: a doubled pipe is an escaped literal, so it stays inside its form.
_FORMS = re.compile(r"(?:\|\||[^|])++")

# An interval ahead of a form's text: such a message picks its form by count, which gettext's
# numbered forms cannot say.
_INTERVAL = re.compile(
    r"""^(?P<interval>
        ({\s*
            (-?\d+(\.\d+)?[\s*,\s*\-?\d+(\.\d+)?]*)
        \s*})

            |

        (?P<left_delimiter>[\[\]])
            \s*
            (?P<left>-Inf|-?\d+(\.\d+)?)
            \s*,\s*
            (?P<right>\+?Inf|-?\d+(\.\d+)?)
            \s*
        (?P<right_delimiter>[\[\]])
    )\s*(?P<message>.*?)$""",
    re.VERBOSE | re.DOTALL,
)

_NAMED_ESCAPES = {"\n": "n", "\t": "t", "\r": "r", "\a": "a", "\v": "v", "\b": "b", "\f": "f"}

_TO_ESCAPE = re.compile(r'[\x00-\x1f"\\]')

# What a form is trimmed of.
_BLANKS = " \t\n\r\0\x0b"

# A plural entry has exactly one singular and one plural id.
_PLURAL_ID_FORMS = 2


@final
class PoFileDumper(FileDumper):
    """Writes a domain as a gettext PO file, UTF-8, with a header naming the locale.

    A message whose id has two forms and whose text has forms too, none of them led by an
    interval, is written as a plural entry: ``msgid`` and ``msgid_plural`` from the id, one
    ``msgstr[n]`` per form of the text. Any other message is a single entry. In a domain of ICU
    messages a pipe is plain text, so every message there is a single entry.

    A message's ``comments``, ``flags`` and ``sources`` metadata, text or a list of texts, are
    written as its translator comment, flag and reference lines.

    Options:
        path: The directory the files are written under (required).
    """

    __slots__: tuple[str, ...] = ()

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        output = [
            'msgid ""\n',
            'msgstr ""\n',
            '"Content-Type: text/plain; charset=UTF-8\\n"\n',
            '"Content-Transfer-Encoding: 8bit\\n"\n',
            f'"Language: {messages.get_locale()}\\n"\n',
            "\n",
        ]
        icu = domain.endswith(INTL_DOMAIN_SUFFIX)
        for index, (source, target) in enumerate(messages.all(domain).items()):
            if index:
                output.append("\n")
            if isinstance(messages, MetadataAwareInterface):
                output.extend(_comment_lines(messages.get_metadata(source, domain)))
            source_forms = [] if icu else _standard_forms(source)
            target_forms = [] if icu else _standard_forms(target)
            if len(source_forms) == _PLURAL_ID_FORMS and target_forms:
                output.append(f'msgid "{_escape(source_forms[0])}"\n')
                output.append(f'msgid_plural "{_escape(source_forms[1])}"\n')
                output.extend(
                    f'msgstr[{number}] "{_escape(form)}"\n'
                    for number, form in enumerate(target_forms)
                )
            else:
                output.append(f'msgid "{_escape(source)}"\n')
                output.append(f'msgstr "{_escape(target)}"\n')
        return "".join(output)

    @override
    def _get_extension(self) -> str:
        return "po"


def _standard_forms(message: str) -> list[str]:
    """Return the forms of ``message``, or none when a form is led by an interval."""
    parts = message.split("|") if _ONLY_PIPES.fullmatch(message) else _FORMS.findall(message)
    forms: list[str] = []
    for part in parts:
        form = part.replace("||", "|").strip(_BLANKS)
        if _INTERVAL.match(form):
            return []
        forms.append(form)
    return forms


def _comment_lines(metadata: object) -> list[str]:
    if not isinstance(metadata, Mapping):
        return []
    entries = cast("Mapping[str, object]", metadata)
    lines = [f"# {comment}\n" for comment in _texts(entries.get("comments"))]
    flags = entries.get("flags")
    if flags is not None:
        lines.append(f"#, {','.join(_texts(flags))}\n")
    sources = entries.get("sources")
    if sources is not None:
        lines.append(f"#: {' '.join(_texts(sources))}\n")
    return lines


def _texts(value: object) -> list[str]:
    """Return ``value`` as a list of texts: one text, or each item of a list."""
    if value is None:
        return []
    if isinstance(value, list | tuple):
        return [str(item) for item in cast("list[object] | tuple[object, ...]", value)]
    return [str(value)]


def _escape(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        character = match[0]
        if character in _NAMED_ESCAPES:
            return "\\" + _NAMED_ESCAPES[character]
        if character in {'"', "\\"}:
            return "\\" + character
        return f"\\{ord(character):03o}"

    return _TO_ESCAPE.sub(replace, text)
