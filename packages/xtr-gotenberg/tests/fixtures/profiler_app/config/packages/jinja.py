"""Keeps the compiled templates in the test's own folder, beside the profiles."""

from __future__ import annotations

import os
from pathlib import Path

from xtr_dependency_injection import configure
from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(cache=str(Path(os.environ["PROFILER_TEST_FOLDER"]) / "jinja"))
