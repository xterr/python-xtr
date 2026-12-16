from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import DeleteStage


def test_the_pages_to_remove_are_sent() -> None:
    assert DeleteStage("even").to_json() == {"op": "delete", "pages": "even"}


def test_drop_signatures_is_sent_as_a_boolean() -> None:
    assert DeleteStage("1", drop_signatures=False).to_json() == {
        "op": "delete",
        "pages": "1",
        "dropSignatures": False,
    }


def test_empty_pages_are_missing() -> None:
    with pytest.raises(MissingRequiredFieldError, match="pages"):
        _ = DeleteStage("")


def test_it_reads_no_file() -> None:
    assert DeleteStage("1").files() == ()
