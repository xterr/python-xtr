from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import StampPdfStage

_LETTERHEAD = MultipartFile(b"%PDF", "a b(1).pdf")


def test_the_source_is_named_by_the_file_it_reads() -> None:
    assert StampPdfStage(_LETTERHEAD).to_json() == {"op": "stamp-pdf", "source": "a b(1).pdf"}


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    stage = StampPdfStage(
        _LETTERHEAD,
        source_page=2,
        pages="2-",
        x=0,
        y=0,
        position=StampPosition.TOP,
        scale=0.5,
        opacity=0,
        rotation=90,
    )

    assert stage.to_json() == {
        "op": "stamp-pdf",
        "source": "a b(1).pdf",
        "sourcePage": 2,
        "pages": "2-",
        "x": 0,
        "y": 0,
        "position": "top",
        "scale": 0.5,
        "opacity": 0,
        "rotation": 90,
    }


def test_it_reads_the_source() -> None:
    assert StampPdfStage(_LETTERHEAD).files() == (_LETTERHEAD,)


def test_a_source_page_before_the_first_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="source_page"):
        _ = StampPdfStage(_LETTERHEAD, source_page=0)


@pytest.mark.parametrize("scale", [0, -0.5])
def test_a_scale_of_0_or_less_is_refused(scale: float) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="scale"):
        _ = StampPdfStage(_LETTERHEAD, scale=scale)


def test_an_opacity_above_1_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="opacity"):
        _ = StampPdfStage(_LETTERHEAD, opacity=2)
