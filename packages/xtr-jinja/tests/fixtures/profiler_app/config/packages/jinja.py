"""Templates in the fixture's own directory, and none compiled to disk."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/profiler_app/templates",
        # Nothing is written into the package while its tests run.
        cache=False,
    )
