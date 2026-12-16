from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import DetachStage


def test_the_name_of_the_embedded_file_is_sent() -> None:
    assert DetachStage("invoice.xml").to_json() == {"op": "detach", "name": "invoice.xml"}


def test_an_empty_name_is_missing() -> None:
    with pytest.raises(MissingRequiredFieldError, match="name"):
        _ = DetachStage("")


def test_it_reads_no_file() -> None:
    assert DetachStage("invoice.xml").files() == ()
