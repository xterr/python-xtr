from __future__ import annotations

import pytest

from xtr_asset import EmptyVersionStrategy

pytestmark = pytest.mark.anyio


async def test_a_path_is_left_as_it_is() -> None:
    versioned = await EmptyVersionStrategy().apply_version("/images/logo.png#top")

    assert versioned == "/images/logo.png#top"


async def test_the_version_is_empty() -> None:
    version = await EmptyVersionStrategy().version("/images/logo.png")

    assert version == ""
