from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import StandardFont


@pytest.mark.parametrize("font", list(StandardFont))
def test_a_font_is_sent_as_the_name_gotenberg_reads(font: StandardFont) -> None:
    assert f"{font}" == font.value


def test_a_font_is_read_back_from_its_name() -> None:
    assert StandardFont("Helvetica-BoldOblique") is StandardFont.HELVETICA_BOLD_OBLIQUE
