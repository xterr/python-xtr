"""A bundle shipping templates beside its code, as a library's bundle does."""

from __future__ import annotations

from pathlib import Path
from typing import final, override

from xtr_dependency_injection import Bundle, as_bundle

__all__ = ["FixtureBundle"]


@final
@as_bundle("fixture")
class FixtureBundle(Bundle):
    """Contributes nothing but its ``templates`` directory, read as the ``fixture`` namespace."""

    @override
    def get_path(self) -> str:
        # The package holding it is the test suite's; its files are here.
        return str(Path(__file__).parent)
