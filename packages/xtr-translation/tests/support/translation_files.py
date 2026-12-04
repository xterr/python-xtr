"""Translation files written for the push, pull and source-update commands to read."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation.loader import XliffFileLoader

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

__all__ = ["file_names", "read_xliff", "write_xliff", "write_yaml"]


def write_xliff(
    directory: Path,
    messages: Mapping[str, str] | None = None,
    locale: str = "en",
    file_name: str = "messages.%locale%.xlf",
    *,
    version: str = "1.2",
) -> Path:
    """Write ``messages`` — ``{"note": "NOTE"}`` by default — as an XLIFF file of ``locale``.

    Each message's source is its id. ``%locale%`` in ``file_name`` stands for ``locale``.
    """
    units = messages if messages is not None else {"note": "NOTE"}
    if version == "1.2":
        body = "".join(
            f'<trans-unit id="{key}"><source>{key}</source><target>{text}</target></trans-unit>'
            for key, text in units.items()
        )
        content = (
            '<?xml version="1.0"?>\n'
            '<xliff version="1.2" xmlns="urn:oasis:names:tc:xliff:document:1.2">'
            f'<file source-language="en" target-language="{locale}" datatype="plaintext" '
            f'original="file.ext"><body>{body}</body></file></xliff>\n'
        )
    else:
        body = "".join(
            f'<unit id="{key}"><segment><source>{key}</source><target>{text}</target>'
            "</segment></unit>"
            for key, text in units.items()
        )
        content = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<xliff xmlns="urn:oasis:names:tc:xliff:document:2.0" version="2.0" srcLang="en" '
            f'trgLang="{locale}"><file id="messages.{locale}">{body}</file></xliff>\n'
        )
    path = directory / file_name.replace("%locale%", locale)
    _ = path.write_text(content, encoding="utf-8")
    return path


def write_yaml(directory: Path, messages: Mapping[str, str], locale: str) -> Path:
    """Write ``messages`` as the flat YAML file of the ``messages`` domain in ``locale``."""
    path = directory / f"messages.{locale}.yml"
    _ = path.write_text("".join(f"{key}: {text}\n" for key, text in messages.items()))
    return path


def read_xliff(path: Path, locale: str = "en") -> dict[str, str]:
    """Return the messages of the XLIFF file at ``path``, in the order it holds them."""
    return XliffFileLoader().load(path, locale).all("messages")


def file_names(directory: Path) -> list[str]:
    """Return the names of the files in ``directory``, sorted."""
    return sorted(path.name for path in directory.iterdir())
