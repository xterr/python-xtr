"""How a live test asks a route for a file, and checks what Gotenberg answered."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, assert_never, cast, final

import pytest

from tests.live.samples import Samples
from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.builder import AbstractBuilder, AbstractFileBuilder

if TYPE_CHECKING:
    from xtr_gotenberg import GotenbergPdfInterface
    from xtr_gotenberg.result import GotenbergFileResult

__all__ = [
    "JPEG",
    "PDF",
    "PNG",
    "REFUSED_UNKNOWN_FIELD",
    "WEBP",
    "ZIP",
    "FileAnswer",
    "FileRoute",
    "PdfAnswer",
    "check_answer",
    "entry",
    "page_count",
    "with_unknown_field",
]

# What each kind of file starts with.
PDF: Final = b"%PDF-"
PNG: Final = b"\x89PNG\r\n\x1a\n"
JPEG: Final = b"\xff\xd8\xff"
WEBP: Final = b"RIFF"
ZIP: Final = b"PK\x03\x04"

_UNKNOWN_FIELD: Final = "xtrUnknownOption"
REFUSED_UNKNOWN_FIELD: Final = rf"HTTP 400: .*'{_UNKNOWN_FIELD}' is unknown to this route"
"""What a :class:`ClientError` says when Gotenberg refuses :func:`with_unknown_field`'s field."""


@final
@dataclass(frozen=True, slots=True)
class PdfAnswer:
    """A PDF of ``pages`` pages, read with ``password`` when it is encrypted."""

    pages: int
    password: str | None = None


@final
@dataclass(frozen=True, slots=True)
class FileAnswer:
    """Another file: the content type Gotenberg gives it, and the bytes it starts with."""

    content_type: str
    starts_with: bytes


type Answer = PdfAnswer | FileAnswer


@final
@dataclass(frozen=True, slots=True)
class FileRoute:
    """How to ask one route for a file, and the file it answers with."""

    build: Callable[[GotenbergInterface, Samples], AbstractFileBuilder]
    answer: Answer


async def check_answer(
    pdf: GotenbergPdfInterface, result: GotenbergFileResult, answer: Answer
) -> None:
    """Read ``result`` whole and check it is ``answer``, counting a PDF's pages with ``pdf``."""
    content = b"".join([chunk async for chunk in result.chunks()])
    match answer:
        case PdfAnswer(pages=pages, password=password):
            assert (result.get_content_type(), content[: len(PDF)]) == ("application/pdf", PDF)
            assert await page_count(pdf, content, password) == pages
        case FileAnswer(content_type=content_type, starts_with=starts_with):
            assert (result.get_content_type(), content[: len(starts_with)]) == (
                content_type,
                starts_with,
            )
        case _:  # exhaustive over Answer
            assert_never(answer)


async def page_count(pdf: GotenbergPdfInterface, content: bytes, password: str | None) -> int:
    """Return how many pages the PDF ``content`` has, as Gotenberg's ``info`` route reads it."""
    info = pdf.info().files(("answer.pdf", content))
    if password is not None:
        info = info.password(password)
    pages = entry(await (await info.generate()).json(), "answer.pdf", "pages")
    assert isinstance(pages, int)
    return pages


def entry(found: object, *path: str | int) -> object:
    """Return what the JSON ``found`` holds at ``path``: a key of an object, an index of a list.

    Fails the test, naming what was found, when nothing is there.
    """
    held = found
    for step in path:
        match held, step:
            case Mapping(), str() if step in held:
                held = cast("Mapping[str, object]", held)[step]
            case Sequence(), int() if step < len(held):
                held = held[step]
            case _:
                pytest.fail(f"Nothing at {path!r} in {found!r}")
    return held


def with_unknown_field[BuilderT: AbstractBuilder[object, object]](builder: BuilderT) -> BuilderT:
    """Return ``builder`` sending a form field no Gotenberg route knows, as a raw field.

    The builder's body bag takes any field, the way a behaviour adds one, and sends a field
    no normalizer is declared for as it is.
    """
    builder.get_body_bag().set(_UNKNOWN_FIELD, "1")
    return builder
