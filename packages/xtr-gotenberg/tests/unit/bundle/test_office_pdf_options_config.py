from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_gotenberg.builder.pdf import OfficePdfBuilder
from xtr_gotenberg.bundle import OfficePdfOptionsConfig
from xtr_gotenberg.enumeration import NativePdfa, NativePdfua, PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

_PLANTED = "planted-secret"


def test_it_configures_the_office_builder() -> None:
    assert OfficePdfOptionsConfig.builder_class is OfficePdfBuilder


def test_the_password_is_kept_out_of_its_repr() -> None:
    assert _PLANTED not in repr(OfficePdfOptionsConfig(password=_PLANTED))


@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("initial_page", 1),
        ("zoom", 1),
        ("open_bookmark_levels", -1),
        ("open_bookmark_levels", 1),
        ("open_bookmark_levels", 10),
        ("native_watermark_color", "#7ffe7f"),
        ("native_watermark_font_size", 0),
        ("native_watermark_rotation", -45.5),
        ("native_quality", 1),
        ("native_quality", 100),
        ("downscale_images_to", 0),
        ("locale", "es-419"),
        ("paper_width", "210mm"),
        ("paper_height", 11),
    ],
)
def test_a_value_libreoffice_takes_is_taken(option: str, value: object) -> None:
    config = replace(OfficePdfOptionsConfig(paper_size=PaperSize.A4), **{option: value})

    assert getattr(config, option) == value


@pytest.mark.parametrize(
    ("option", "value", "requirement"),
    [
        ("initial_page", 0, "1 or more"),
        ("zoom", 0, "1 or more"),
        ("open_bookmark_levels", 0, "-1, or from 1 to 10"),
        ("open_bookmark_levels", 11, "-1, or from 1 to 10"),
        ("native_watermark_color", "green", "a #rrggbb color"),
        ("native_watermark_font_size", -1, "0 or more"),
        ("native_watermark_rotation", float("nan"), "a finite number"),
        ("native_quality", 0, "from 1 to 100"),
        ("native_quality", 101, "from 1 to 100"),
        ("downscale_images_to", -1, "0 or more"),
        ("locale", "en_US", "a language tag"),
    ],
)
def test_a_value_libreoffice_refuses_is_refused_naming_its_option(
    option: str, value: object, requirement: str
) -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=f"{option} .* must be {requirement}"
    ):
        _ = replace(OfficePdfOptionsConfig(), **{option: value})


@pytest.mark.parametrize("option", ["paper_width", "paper_height"])
def test_what_is_no_length_is_refused_naming_it(option: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=f"{option} of .*is not a length"):
        _ = replace(OfficePdfOptionsConfig(paper_size=PaperSize.A4), **{option: "8.5xx"})


def test_both_sides_of_the_paper_are_taken_together() -> None:
    config = OfficePdfOptionsConfig(paper_width="210mm", paper_height="297mm")

    assert (config.paper_width, config.paper_height) == ("210mm", "297mm")


@pytest.mark.parametrize(("given", "missing"), [("width", "height"), ("height", "width")])
def test_one_side_of_the_paper_without_the_other_or_a_size_is_refused(
    given: str, missing: str
) -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=f"paper_{given} with no paper_{missing}"
    ):
        _ = replace(OfficePdfOptionsConfig(), **{f"paper_{given}": "210mm"})


def test_one_side_of_the_paper_overrides_that_of_its_size() -> None:
    config = OfficePdfOptionsConfig(paper_size=PaperSize.A4, paper_width="8.5in")

    assert (config.paper_size, config.paper_width) == (PaperSize.A4, "8.5in")


def test_a_watermark_across_the_page_and_a_tiled_one_are_refused_together() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="one watermark"):
        _ = OfficePdfOptionsConfig(
            native_watermark_text="DRAFT", native_tiled_watermark_text="CONFIDENTIAL"
        )


def test_an_empty_watermark_leaves_the_other_one_free() -> None:
    config = OfficePdfOptionsConfig(native_watermark_text="", native_tiled_watermark_text="DRAFT")

    assert config.native_tiled_watermark_text == "DRAFT"


def test_pdf_a_4_with_pdf_ua_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="PDF/A-4 with PDF/UA"):
        _ = OfficePdfOptionsConfig(
            native_pdfa=NativePdfa.PDF_A_4, native_pdfua=NativePdfua.PDF_UA_1
        )


def test_an_earlier_pdf_a_with_pdf_ua_is_taken() -> None:
    config = OfficePdfOptionsConfig(
        native_pdfa=NativePdfa.PDF_A_2B, native_pdfua=NativePdfua.PDF_UA_1
    )

    assert (config.native_pdfa, config.native_pdfua) == (NativePdfa.PDF_A_2B, NativePdfua.PDF_UA_1)
