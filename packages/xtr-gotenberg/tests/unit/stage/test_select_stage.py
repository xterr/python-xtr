from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import SelectStage


def test_the_pages_to_keep_are_sent() -> None:
    assert SelectStage("3,1-2").to_json() == {"op": "select", "pages": "3,1-2"}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert SelectStage("1", drop_signatures=True).to_json() == {
        "op": "select",
        "pages": "1",
        "dropSignatures": True,
    }


def test_blank_pages_are_missing() -> None:
    with pytest.raises(MissingRequiredFieldError, match="pages"):
        _ = SelectStage(" ")


def test_it_reads_no_file() -> None:
    assert SelectStage("1").files() == ()
