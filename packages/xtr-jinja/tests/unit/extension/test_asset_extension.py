from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_asset import (
    AssetNotFoundError,
    DevServer,
    EntryTagRenderer,
    ManifestError,
    ManifestInterface,
    ManifestVersionStrategy,
    NullContext,
    Packages,
    PathPackage,
    RenderedTags,
    StaticVersionStrategy,
    ViteManifest,
)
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

from tests.support.locators import locator
from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import JinjaRuntimeError
from xtr_jinja.extension.asset_extension import AssetExtension

if TYPE_CHECKING:
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

MANIFEST = Path(__file__).parents[2] / "fixtures" / "bridge_asset_csp_app" / "manifest.json"
NONCES = re.compile(r'nonce="([^"]*)"')
TAGS = re.compile(r"<(?:script|link) ")


def _extension(*, adds_nonce: bool) -> AssetExtension:
    """Build the extension over an ``app`` package reading the fixture's manifest under /build.

    A ``static`` package next to it reads no manifest.
    """
    manifest = ViteManifest(MANIFEST, reload=False)
    context = NullContext("", secure=False)
    app = PathPackage("/build", ManifestVersionStrategy(manifest), context)
    static = PathPackage("/static", StaticVersionStrategy("v7"), context)
    packages = Packages(app, {"app": app, "static": static})
    manifests = locator(ManifestInterface, {"app": manifest})
    renderer = EntryTagRenderer(packages, manifests, locator(DevServer, {}), debug=False)
    return AssetExtension(packages, renderer, manifests, adds_nonce=adds_nonce)


def _policy_context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), ShaComputer("sha256"))


@final
@as_bundle("asset_extension_unit")
class _UnitBundle(Bundle[NoConfig]):
    """Holds what one response renders and its policy, one per unit of work, as the bundles do."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(RenderedTags, lifetime="scoped")
        _ = services.set(_policy_context, lifetime="scoped")


@final
@as_bundle("asset_extension_unit_without_policy")
class _UnitWithoutPolicyBundle(Bundle[NoConfig]):
    """Holds what one response renders, and no policy: the csp bundle is not active."""

    @override
    def load_extension(
        self, config: NoConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        _ = services.set(RenderedTags, lifetime="scoped")


def _kernel(bundle: type[Bundle[NoConfig]] = _UnitBundle) -> Kernel:
    return Kernel(__name__, env="test", bundles={bundle: {"all": True}}, resources=())


async def _nonce_of(unit: ContainerInterface) -> str | None:
    """Return the nonce ``unit`` minted, if it did; reading it signs ``script-src``."""
    context = await unit.get(PolicyContext)
    return context.nonce("script") if context.nonce_issued() else None


def test_it_adds_the_asset_functions() -> None:
    assert sorted(_extension(adds_nonce=False).get_functions()) == [
        "asset",
        "asset_integrity",
        "asset_version",
        "entry_link_tags",
        "entry_script_tags",
    ]


async def test_asset_is_the_url_of_the_built_file() -> None:
    assert await _extension(adds_nonce=False).asset("src/main.ts") == "/build/assets/main-A1.js"


async def test_asset_reads_the_package_it_names() -> None:
    url = await _extension(adds_nonce=False).asset("logo.png", "static")

    assert url == "/static/logo.png?v7"


async def test_an_asset_the_build_never_wrote_is_refused() -> None:
    with pytest.raises(AssetNotFoundError, match=re.escape('"src/main.ts"')):
        _ = await _extension(adds_nonce=False).asset("src/mian.ts")


async def test_asset_version_is_the_version_of_the_path() -> None:
    assert await _extension(adds_nonce=False).asset_version("src/main.ts") == "assets/main-A1.js"


async def test_asset_integrity_is_the_hash_the_manifest_wrote() -> None:
    assert await _extension(adds_nonce=False).asset_integrity("src/main.ts") == "sha384-TEST"


async def test_asset_integrity_of_a_file_without_a_hash_is_empty() -> None:
    assert await _extension(adds_nonce=False).asset_integrity("src/logo.svg", "app") == ""


async def test_asset_integrity_of_a_package_reading_no_manifest_is_refused() -> None:
    with pytest.raises(ManifestError, match='"static"'):
        _ = await _extension(adds_nonce=False).asset_integrity("logo.png", "static")


async def test_asset_integrity_of_an_unnamed_default_package_is_refused() -> None:
    manifest = ViteManifest(MANIFEST, reload=False)
    unnamed = PathPackage("", ManifestVersionStrategy(manifest), NullContext("", secure=False))
    packages = Packages(unnamed, {})
    manifests = locator(ManifestInterface, {"app": manifest})
    renderer = EntryTagRenderer(packages, manifests, locator(DevServer, {}), debug=False)
    extension = AssetExtension(packages, renderer, manifests, adds_nonce=False)

    with pytest.raises(ManifestError, match="no name"):
        _ = await extension.asset_integrity("src/main.ts")


async def test_entry_tags_outside_a_unit_of_work_are_refused() -> None:
    with pytest.raises(JinjaRuntimeError, match="unit of work"):
        _ = await _extension(adds_nonce=False).entry_script_tags("src/main.ts")


async def test_every_script_tag_carries_the_nonce_signing_scripts() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        tags = await _extension(adds_nonce=True).entry_script_tags("src/main.ts")
        signed = set((await unit.get(PolicyContext)).signatures())
        nonce = await _nonce_of(unit)

    assert NONCES.findall(tags) == [nonce] * len(TAGS.findall(tags))
    assert len(TAGS.findall(tags)) == 2
    assert signed == {"script-src"}


async def test_every_stylesheet_carries_the_nonce_signing_styles() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        tags = await _extension(adds_nonce=True).entry_link_tags("src/main.ts")
        signed = set((await unit.get(PolicyContext)).signatures())
        nonce = await _nonce_of(unit)

    assert NONCES.findall(tags) == [nonce] * 2
    assert signed == {"style-src"}


async def test_a_nonce_the_template_gives_wins() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        tags = await _extension(adds_nonce=True).entry_link_tags(
            "src/main.ts", attributes={"nonce": "given"}
        )
        nonce = await _nonce_of(unit)

    assert (NONCES.findall(tags), nonce) == (["given", "given"], None)


async def test_without_the_policy_no_nonce_is_written() -> None:
    kernel = _kernel(_UnitWithoutPolicyBundle)
    async with await kernel.boot() as booted, unit_of_work(booted.container):
        tags = await _extension(adds_nonce=False).entry_script_tags("src/main.ts")

    assert "nonce" not in tags


async def test_the_attributes_the_template_gives_are_written_on_every_tag() -> None:
    kernel = _kernel(_UnitWithoutPolicyBundle)
    async with await kernel.boot() as booted, unit_of_work(booted.container):
        tags = await _extension(adds_nonce=False).entry_link_tags(
            "src/main.ts", "app", {"media": "print"}
        )

    assert tags.count('media="print"') == 2


async def test_a_file_one_entry_loaded_is_not_loaded_again_by_the_next() -> None:
    kernel = _kernel(_UnitWithoutPolicyBundle)
    async with await kernel.boot() as booted, unit_of_work(booted.container):
        first = await _extension(adds_nonce=False).entry_script_tags("src/main.ts")
        second = await _extension(adds_nonce=False).entry_script_tags("src/main.ts")

    assert (bool(first), second) == (True, "")


async def test_a_template_writes_the_tags_as_markup() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [_extension(adds_nonce=False)], {}
    )
    template = environment.from_string("{{ entry_link_tags('src/main.ts') }}")

    kernel = _kernel(_UnitWithoutPolicyBundle)
    async with await kernel.boot() as booted, unit_of_work(booted.container):
        rendered = await template.render_async()

    assert rendered == (
        '<link rel="stylesheet" href="/build/assets/main-A1.css">\n'
        '<link rel="stylesheet" href="/build/assets/shared-B2.css">'
    )
