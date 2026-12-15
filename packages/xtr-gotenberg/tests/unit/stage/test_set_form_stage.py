from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import SetFormStage


def test_a_text_is_sent_as_a_string_and_several_selections_as_an_array() -> None:
    stage = SetFormStage({"name": "Ada", "agree": "Yes", "languages": ("en", "fr")})

    assert stage.to_json() == {
        "op": "set-form",
        "fields": {"name": "Ada", "agree": "Yes", "languages": ["en", "fr"]},
    }


def test_a_form_filling_nothing_is_missing_its_fields() -> None:
    with pytest.raises(MissingRequiredFieldError, match="fields"):
        _ = SetFormStage({})


def test_it_reads_no_file() -> None:
    assert SetFormStage({"name": "Ada"}).files() == ()
