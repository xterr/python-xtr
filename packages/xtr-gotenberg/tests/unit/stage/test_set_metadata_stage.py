from __future__ import annotations

import pytest

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import SetMetadataStage


def test_only_the_entries_given_are_sent() -> None:
    assert SetMetadataStage(title="Report").to_json() == {"op": "set-metadata", "title": "Report"}


def test_every_entry_is_sent_under_its_name() -> None:
    stage = SetMetadataStage(
        title="Report",
        author="Ada",
        subject="Sales",
        keywords="q3, sales",
        creator="Writer",
        producer="Printer",
        creation_date="D:20261001090000Z",
        mod_date="D:2026",
    )

    assert stage.to_json() == {
        "op": "set-metadata",
        "title": "Report",
        "author": "Ada",
        "subject": "Sales",
        "keywords": "q3, sales",
        "creator": "Writer",
        "producer": "Printer",
        "creationDate": "D:20261001090000Z",
        "modDate": "D:2026",
    }


@pytest.mark.parametrize(
    "date",
    [
        "D:2026",
        "D:202610",
        "D:20261001090000",
        "D:20261001090000Z",
        "D:20261001090000+01'00'",
        "D:20261001090000-05'30",
        "D:20261001090000+0100",
        "D:20261231235959Z",
    ],
)
def test_a_pdf_date_is_taken(date: str) -> None:
    assert SetMetadataStage(creation_date=date).creation_date == date


@pytest.mark.parametrize(
    "date",
    [
        "2026-10-01",
        "D:26",
        "D:20261301",
        "D:20261000",
        "D:20261032",
        "D:2026100124",
        "D:202610012360",
        "D:20261001235960",
        "D:20261001090000+01'60'",
        "D:20261001090000'30'",
        "D:٢٠٢٦",
        "D:2026\n",
    ],
)
def test_anything_but_a_pdf_date_is_refused(date: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"mod_date.*PDF date"):
        _ = SetMetadataStage(mod_date=date)


def test_it_reads_no_file() -> None:
    assert SetMetadataStage().files() == ()
