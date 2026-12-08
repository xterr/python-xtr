"""The console the command tests drive."""

from __future__ import annotations

import pytest
from xtr_console import Application

from tests.support.console import console_kernel, running

pytestmark = pytest.mark.anyio


async def test_the_console_is_assembled_from_the_container() -> None:
    async with running(console_kernel()) as (application, _container):
        assert isinstance(application, Application)
