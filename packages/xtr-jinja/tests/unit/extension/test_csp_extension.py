from __future__ import annotations

from typing import final, override

import jinja2
import pytest
from xtr_csp import NonceGenerator, PolicyContext, ShaComputer
from xtr_dependency_injection import (
    Bundle,
    ContainerBuilder,
    Kernel,
    NoConfig,
    ServiceConfigurator,
    as_bundle,
    unit_of_work,
)

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import JinjaRuntimeError, LogicError
from xtr_jinja.extension.csp_extension import CspExtension
from xtr_jinja.extension.csp_tag import CSP_ATTRIBUTE, CspTag

pytestmark = pytest.mark.anyio


def _policy_context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), ShaComputer("sha256"))


@final
@as_bundle("csp_extension_unit")
class _PolicyBundle(Bundle[NoConfig]):
    """Holds one policy context per unit of work, as the csp bundle does."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(_policy_context, lifetime="scoped")


def _kernel() -> Kernel:
    return Kernel(__name__, env="test", bundles={_PolicyBundle: {"all": True}}, resources=())


def test_it_adds_the_csp_nonce_function() -> None:
    assert list(CspExtension().get_functions()) == ["csp_nonce"]


def test_it_adds_the_csp_tags() -> None:
    assert CspExtension().get_tags() == (CspTag,)


def test_it_hands_the_tags_how_to_reach_the_policy_context() -> None:
    extension = CspExtension()

    assert extension.get_environment_attributes() == {
        CSP_ATTRIBUTE: extension.current_policy_context
    }


async def test_the_nonce_is_the_one_of_the_current_unit_of_work() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        nonce = await CspExtension().csp_nonce("script")
        context = await unit.get(PolicyContext)

    assert context.signatures() == {"script-src": [f"'nonce-{nonce}'"]}


async def test_a_style_nonce_signs_styles() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        nonce = await CspExtension().csp_nonce("style")
        context = await unit.get(PolicyContext)

    assert context.signatures() == {"style-src": [f"'nonce-{nonce}'"]}


async def test_a_nonce_for_anything_but_scripts_and_styles_is_refused() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container):
        with pytest.raises(LogicError, match='"script" or "style"'):
            _ = await CspExtension().csp_nonce("img")


async def test_outside_a_unit_of_work_the_nonce_is_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = await CspExtension().csp_nonce("script")


async def test_the_policy_context_is_the_one_of_the_current_unit_of_work() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        resolved = await CspExtension().current_policy_context()
        context = await unit.get(PolicyContext)

    assert resolved is context


async def test_a_template_awaits_the_nonce() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [CspExtension()], {}
    )
    template = environment.from_string("<script nonce=\"{{ csp_nonce('script') }}\"></script>")

    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        rendered = await template.render_async()
        nonce = (await unit.get(PolicyContext)).nonce("script")

    assert rendered == f'<script nonce="{nonce}"></script>'
