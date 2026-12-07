from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from xtr_clock import Clock

# The kernel's own plugin keeps the factory code of every kernel a test builds out of this
# package's directory.
pytest_plugins = ["xtr_clock.pytest_plugin", "xtr_dependency_injection.testing.pytest_plugin"]

if TYPE_CHECKING:
    from collections.abc import Generator


def pytest_configure(config: pytest.Config) -> None:
    # tmp_path directories stay in the package's own .tmp/, never in the system temp
    # directory, wherever pytest is started from. An explicit --basetemp still wins.
    chosen: object = config.getoption("basetemp")
    if chosen is None:
        scratch = Path(__file__).resolve().parents[1] / ".tmp"
        scratch.mkdir(exist_ok=True)
        config.option.basetemp = str(scratch / "pytest")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def _isolate_clock() -> Generator[None]:
    """Keep a test that installs a clock from reaching the next one.

    Reinstalling the clock already in force changes nothing, and leaving the
    scope restores both the clock for this context and the process-wide
    fallback that `Clock.set` writes.
    """
    with Clock.using(Clock.get()):
        yield
