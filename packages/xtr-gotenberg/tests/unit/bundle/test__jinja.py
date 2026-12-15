"""The template functions are registered while the jinja bundle is active, and only then."""

from __future__ import annotations

import subprocess
import sys
from typing import TYPE_CHECKING, override

import jinja2
import pytest
from xtr_dependency_injection import Bundle, Kernel, as_bundle
from xtr_jinja.bundle import JinjaBundle

from xtr_gotenberg.bundle._jinja import register_template_helpers
from xtr_gotenberg.jinja import GotenbergJinjaExtension

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, NoConfig, ServiceConfigurator
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@as_bundle("gotenberg_jinja_test")
class _Registering(Bundle):
    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        del config
        register_template_helpers(services, builder)


def _kernel(*bundles: type[AnyBundle]) -> Kernel:
    listed: dict[type[AnyBundle], dict[str, bool]] = {_Registering: {"all": True}}
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_gotenberg", env="test", bundles=listed, resources=())


async def test_with_the_jinja_bundle_the_functions_reach_the_environment() -> None:
    async with await _kernel(JinjaBundle).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    assert set(GotenbergJinjaExtension().get_functions()) <= set(environment.globals)


async def test_without_the_jinja_bundle_no_extension_is_registered() -> None:
    async with await _kernel().boot() as booted:
        registered = booted.container.has(GotenbergJinjaExtension)

    assert not registered


def test_the_extension_is_imported_only_once_registered() -> None:
    program = (
        "import sys\n"
        "import xtr_gotenberg.bundle._jinja\n"
        "print('xtr_gotenberg.jinja' in sys.modules)\n"
    )

    result = subprocess.run(  # noqa: S603 — a fixed program on this interpreter, no untrusted input
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "False"
