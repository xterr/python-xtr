from __future__ import annotations

import unicodedata

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import InsertStage

_COVER = MultipartFile(b"%PDF", "cover.pdf")


def test_the_source_is_named_by_the_file_it_reads() -> None:
    assert InsertStage(_COVER).to_json() == {"op": "insert", "source": "cover.pdf"}


def test_a_decomposed_source_name_is_sent_composed_as_gotenberg_keys_the_upload() -> None:
    upload = MultipartFile(b"%PDF", unicodedata.normalize("NFD", "résumé.pdf"))

    assert InsertStage(upload).to_json()["source"] == unicodedata.normalize("NFC", "résumé.pdf")


def test_every_option_is_sent_under_its_name() -> None:
    stage = InsertStage(_COVER, at=0, source_pages="1-2", drop_signatures=True)

    assert stage.to_json() == {
        "op": "insert",
        "source": "cover.pdf",
        "at": 0,
        "sourcePages": "1-2",
        "dropSignatures": True,
    }


def test_it_reads_the_source() -> None:
    assert InsertStage(_COVER).files() == (_COVER,)


def test_a_position_before_the_first_page_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="at"):
        _ = InsertStage(_COVER, at=-1)


def test_a_source_named_by_nothing_gotenberg_keeps_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="no name"):
        _ = InsertStage(MultipartFile(b"%PDF", "\x01"))
