from __future__ import annotations

import pytest

from xtr_csp import CspError


def test_it_is_caught_as_an_ordinary_exception() -> None:
    with pytest.raises(Exception, match="no such directive") as caught:
        raise CspError("no such directive")

    assert isinstance(caught.value, CspError)
