"""A console application over the jinja bundle, in a project of its own, to run commands in."""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import ModuleType
from typing import TYPE_CHECKING, override

from xtr_console import Application, CommandTester
from xtr_console.bundle import ConsoleBundle
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle

from tests.fixtures.jinja_fixture_bundle import FixtureBundle
from xtr_jinja.bundle import JinjaBundle, JinjaConfig

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable
    from pathlib import Path

__all__ = ["console_kernel", "running"]


def console_kernel(
    project_dir: Path, configure: Callable[[JinjaConfig], JinjaConfig] = lambda config: config
) -> Kernel:
    """A kernel of the jinja, console and fixture bundles whose project is ``project_dir``.

    Its templates are read from ``project_dir/templates`` and its cache written under
    ``project_dir/var``, never in the checkout. ``configure`` changes the jinja configuration.
    """

    @as_bundle("jinja_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(JinjaConfig, configure)

    _ = (project_dir / "pyproject.toml").write_text("", encoding="utf-8")
    package = ModuleType("jinja_app")
    package.__file__ = str(project_dir / "jinja_app" / "__init__.py")
    return Kernel(
        package,
        env="test",
        bundles={
            JinjaBundle: {"all": True},
            ConsoleBundle: {"all": True},
            FixtureBundle: {"all": True},
            Configuring: {"all": True},
        },
        resources=(),
    )


@asynccontextmanager
async def running(kernel: Kernel, command: str) -> AsyncGenerator[CommandTester]:
    """Boot ``kernel`` and hand over a tester running ``command`` in it, wide enough for paths."""
    async with await kernel.boot() as booted:
        yield CommandTester(await booted.container.get(Application), command, width=400)
