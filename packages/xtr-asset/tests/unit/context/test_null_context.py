from __future__ import annotations

import pytest

from xtr_asset import NullContext

pytestmark = pytest.mark.anyio


async def test_the_base_path_is_the_one_given() -> None:
    base_path = await NullContext("/shop", secure=False).base_path()

    assert base_path == "/shop"


async def test_it_is_secure_when_told_so() -> None:
    secure = await NullContext("", secure=True).is_secure()

    assert secure is True


async def test_it_is_not_secure_when_told_so() -> None:
    secure = await NullContext("", secure=False).is_secure()

    assert secure is False
