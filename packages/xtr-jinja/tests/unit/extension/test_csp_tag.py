from __future__ import annotations

from typing import final, override

import jinja2
import pytest
from xtr_csp import (
    InvalidInlineContentError,
    NonceGenerator,
    PolicyContext,
    PolicySealedError,
    ShaComputer,
)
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
from xtr_jinja.exception import LogicError
from xtr_jinja.extension.csp_extension import CspExtension
from xtr_jinja.extension.csp_tag import CspTag

pytestmark = pytest.mark.anyio

_SHA = ShaComputer("sha256")


def _policy_context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), _SHA)


@final
@as_bundle("csp_tag_unit")
class _PolicyBundle(Bundle[NoConfig]):
    """Holds one policy context per unit of work, as the csp bundle does."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(_policy_context, lifetime="scoped")


def _kernel() -> Kernel:
    return Kernel(__name__, env="test", bundles={_PolicyBundle: {"all": True}}, resources=())


def _template(source: str) -> jinja2.Template:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [CspExtension()], {}
    )
    return environment.from_string(source)


async def _render(source: str, **context: object) -> tuple[str, PolicyContext]:
    """Render ``source`` in a unit of work; return it and the unit's policy context."""
    template = _template(source)
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        rendered = await template.render_async(context)
        return rendered, await unit.get(PolicyContext)


async def test_an_inline_script_renders_as_written() -> None:
    rendered, _ = await _render("{% csp_script %}<script>go()</script>{% endcsp_script %}")

    assert rendered == "<script>go()</script>"


async def test_an_inline_script_is_allowed_by_its_hash() -> None:
    _, context = await _render("{% csp_script %}<script>go()</script>{% endcsp_script %}")

    assert context.signatures() == {"script-src": [f"'{_SHA.compute('go()')}'"]}


async def test_an_inline_style_is_allowed_by_its_hash() -> None:
    _, context = await _render("{% csp_style %}<style>p{}</style>{% endcsp_style %}")

    assert context.signatures() == {"style-src": [f"'{_SHA.compute('p{}')}'"]}


async def test_the_hash_is_of_the_code_as_rendered() -> None:
    source = "{% csp_script %}<script>let n = {{ n }};</script>{% endcsp_script %}"

    _, context = await _render(source, n=3)

    assert context.signatures() == {"script-src": [f"'{_SHA.compute('let n = 3;')}'"]}


async def test_a_block_holding_no_script_is_refused() -> None:
    with pytest.raises(InvalidInlineContentError, match="exactly one <script>"):
        _ = await _render("{% csp_script %}<p>text</p>{% endcsp_script %}")


async def test_a_block_rendered_after_the_policy_was_sent_is_refused() -> None:
    template = _template("{% csp_script %}<script>go()</script>{% endcsp_script %}")

    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        (await unit.get(PolicyContext)).seal()
        with pytest.raises(PolicySealedError, match="streamed response"):
            _ = await template.render_async()


async def test_without_the_csp_extension_the_tag_is_refused() -> None:
    environment = jinja2.Environment(extensions=[CspTag], enable_async=True, autoescape=True)
    template = environment.from_string("{% csp_style %}<style></style>{% endcsp_style %}")

    with pytest.raises(LogicError, match="csp extension"):
        _ = await template.render_async()
