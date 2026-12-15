"""Templates in the fixture's own directories, a variable for every template, and no cache."""

from __future__ import annotations

from xtr_dependency_injection import configure

from xtr_jinja.bundle import JinjaConfig


@configure
def jinja() -> JinjaConfig:
    return JinjaConfig(
        default_path="%kernel.project_dir%/tests/fixtures/app_jinja/templates",
        # Relative: read from the project directory.
        paths={"tests/fixtures/app_jinja/emails": "emails"},
        globals={"site_name": "Bookshop"},
        # Nothing is written into the package while its tests run.
        cache=False,
    )
