from __future__ import annotations

import pytest

from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import RedactStage
from xtr_gotenberg.value_object import RedactionRegion

_REGIONS = (RedactionRegion(1, 10, 20, 100, 12), RedactionRegion(2, 0, 0, 50.5, 50.5))


def test_the_regions_are_sent_as_a_json_array() -> None:
    assert RedactStage(_REGIONS, drop_signatures=True).to_json() == {
        "op": "redact",
        "regions": [region.to_json() for region in _REGIONS],
        "dropSignatures": True,
    }


def test_a_redaction_without_a_region_is_missing_one() -> None:
    with pytest.raises(MissingRequiredFieldError, match="region"):
        _ = RedactStage(())


def test_it_reads_no_file() -> None:
    assert RedactStage(_REGIONS).files() == ()
