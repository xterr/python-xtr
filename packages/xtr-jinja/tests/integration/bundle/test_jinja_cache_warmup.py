"""``cache:warmup`` compiles every template of the application and of its bundles."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode

from tests.support.console_kernel import console_kernel, running
from xtr_jinja.cache_warmer import TemplateCacheWarmer

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _templates(project_dir: Path, files: dict[str, str]) -> None:
    (project_dir / "templates").mkdir()
    for name, source in files.items():
        _ = (project_dir / "templates" / name).write_text(source, encoding="utf-8")


def _compiled(project_dir: Path) -> list[Path]:
    return list((project_dir / "var" / "cache" / "test" / "jinja").glob("__jinja2_*"))


async def test_warming_the_cache_compiles_every_template_once(tmp_path: Path) -> None:
    _templates(tmp_path, {"page.html.j2": "page", "notes.md": "not a template"})

    async with running(console_kernel(tmp_path), "cache:warmup") as tester:
        code = await tester.execute()

    assert code == ExitCode.SUCCESS
    # The page, the fixture bundle's two templates and this package's own panel template, each
    # under one of its names.
    assert len(_compiled(tmp_path)) == 4


async def test_a_template_that_does_not_compile_leaves_the_warmup_successful(
    tmp_path: Path,
) -> None:
    _templates(tmp_path, {"page.html.j2": "page", "broken.html.j2": "{% if %}"})

    async with running(console_kernel(tmp_path), "cache:warmup") as tester:
        code = await tester.execute()

    assert code == ExitCode.SUCCESS
    # Everything of the test above but the broken template.
    assert len(_compiled(tmp_path)) == 4


async def test_without_a_cache_no_warmer_is_registered(tmp_path: Path) -> None:
    kernel = console_kernel(tmp_path, lambda config: replace(config, cache=False))

    async with await kernel.boot() as booted:
        registered = booted.container.has(TemplateCacheWarmer)

    assert not registered


async def test_with_a_cache_the_warmer_is_registered(tmp_path: Path) -> None:
    async with await console_kernel(tmp_path).boot() as booted:
        registered = booted.container.has(TemplateCacheWarmer)

    assert registered
