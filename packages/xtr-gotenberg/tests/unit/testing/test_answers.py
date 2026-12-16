from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_client_contracts.exception import TransportError

from xtr_gotenberg.testing._answers import AnsweredFile, acknowledgement
from xtr_gotenberg.version import version_policy

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


async def test_a_file_answer_is_a_success_carrying_the_file() -> None:
    response = AnsweredFile.of(b"%PDF-1.7", "report.pdf", "application/pdf").response()

    assert (response.get_status_code(), await response.get_content()) == (200, b"%PDF-1.7")


def test_a_file_answer_names_the_file_as_gotenberg_does() -> None:
    response = AnsweredFile.of(b"%PDF-1.7", "report.pdf", None).response()

    assert response.get_header_line("Content-Disposition") == 'attachment; filename="report.pdf"'


def test_a_file_answer_says_what_kind_of_file_it_carries() -> None:
    response = AnsweredFile.of(b"\x89PNG", "shot.png", "image/png").response()

    assert response.get_header_line("Content-Type") == "image/png"


def test_a_file_answer_without_a_kind_carries_what_its_name_suggests() -> None:
    response = AnsweredFile.of(b"\x89PNG", "shot.png", None).response()

    assert response.get_header_line("Content-Type") == "image/png"


def test_a_file_answer_comes_from_the_pinned_gotenberg() -> None:
    response = AnsweredFile.of(b"%PDF-1.7", "report.pdf", None).response()

    assert response.get_header_line("Gotenberg-Version") == str(version_policy.PINNED)


async def test_a_path_is_answered_with_the_bytes_of_its_file(tmp_path: Path) -> None:
    document = tmp_path / "report.pdf"
    _ = document.write_bytes(b"%PDF-on-disk")

    response = AnsweredFile.of(document, "report.pdf", None).response()

    assert await response.get_content() == b"%PDF-on-disk"


async def test_a_file_answer_is_read_once_as_the_client_reads_gotenberg() -> None:
    response = AnsweredFile.of(b"%PDF-1.7", "report.pdf", None).response()
    _ = await response.get_content()

    with pytest.raises(TransportError):
        _ = await response.get_content()


async def test_each_file_answer_carries_the_whole_file() -> None:
    answered = AnsweredFile.of(b"%PDF-1.7", "report.pdf", None)
    first, second = answered.response(), answered.response()

    _ = await first.get_content()

    assert await second.get_content() == b"%PDF-1.7"


async def test_an_acknowledgement_is_an_empty_no_content() -> None:
    response = acknowledgement()

    assert (response.get_status_code(), await response.get_content()) == (204, b"")
