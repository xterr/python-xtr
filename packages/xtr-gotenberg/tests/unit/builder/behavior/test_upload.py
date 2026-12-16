from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.builder.behavior._upload import upload
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from pathlib import Path


def _file(directory: Path, name: str) -> Path:
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_bytes(b"%PDF-1.7")
    return path


def test_a_path_is_uploaded_under_its_last_segment_and_read_only_when_sent(
    tmp_path: Path,
) -> None:
    path = _file(tmp_path, "invoices/2026/report.pdf")

    assert upload(path) == MultipartFile(path, "report.pdf")


@pytest.mark.parametrize("name", ["missing.pdf", "invoices"])
def test_a_path_naming_no_file_is_refused_naming_it(tmp_path: Path, name: str) -> None:
    (tmp_path / "invoices").mkdir()
    path = tmp_path / name

    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape(repr(str(path)))):
        _ = upload(path)


def test_a_multipart_file_read_from_a_path_naming_no_file_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "missing.pdf"

    with pytest.raises(InvalidBuilderConfigurationError, match=r"missing\.pdf"):
        _ = upload(MultipartFile(path, "report.pdf"))


def test_bytes_are_uploaded_under_the_name_given_with_them() -> None:
    assert upload(("report.pdf", b"%PDF-1.7")) == MultipartFile(b"%PDF-1.7", "report.pdf")


def test_a_multipart_file_keeps_its_content_and_its_content_type() -> None:
    file = MultipartFile(b"%PDF-1.7", "report.pdf", "application/pdf")

    assert upload(file) == file


@pytest.mark.parametrize(
    ("name", "uploaded"),
    [
        ("dir/sub/x.pdf", "x.pdf"),
        ("back\\slash.pdf", "slash.pdf"),
        ("tab\there.pdf", "tabhere.pdf"),
        (unicodedata.normalize("NFD", "résumé.pdf"), unicodedata.normalize("NFC", "résumé.pdf")),
        ("a b(1).pdf", "a b(1).pdf"),
    ],
)
def test_a_name_is_the_one_gotenberg_keys_the_upload_by(name: str, uploaded: str) -> None:
    assert upload((name, b"%PDF")).filename == uploaded


def test_a_multipart_file_s_name_is_sanitized_too() -> None:
    file = MultipartFile(b"%PDF", unicodedata.normalize("NFD", "rés\x07umé.pdf"), "application/pdf")

    assert upload(file) == MultipartFile(
        b"%PDF", unicodedata.normalize("NFC", "résumé.pdf"), "application/pdf"
    )


@pytest.mark.parametrize("name", ["dir/", "\x01\x02", "dir/\t"])
def test_a_name_left_empty_once_sanitized_is_refused(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="no name"):
        _ = upload((name, b"%PDF"))
