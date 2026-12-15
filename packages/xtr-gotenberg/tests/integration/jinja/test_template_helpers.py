"""In an application with the jinja bundle, a page template uploads the files it links to."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Final, override

import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle
from xtr_http_client import MockHttpClient, MockResponse
from xtr_http_client.bundle import HttpClientConfig, ScopedClientConfig
from xtr_http_client_contracts import MultipartFile
from xtr_jinja.bundle import JinjaBundle, JinjaConfig

from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.bundle import GotenbergBundle, GotenbergConfig
from xtr_gotenberg.jinja import GotenbergJinjaExtension

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

_TEMPLATES: Final = Path(__file__).resolve().parents[2] / "fixtures" / "templates"
_HTTP_CLIENT: Final = HttpClientConfig(
    mock_response_factory=True,
    scoped_clients={"gotenberg": ScopedClientConfig(base_uri="http://gotenberg.test:3000/")},
)


def _kernel(assets: Path, *, templated: bool) -> Kernel:
    """A kernel of the gotenberg bundle finding assets in ``assets``; of jinja if ``templated``."""

    @as_bundle("gotenberg_jinja_test")
    class Configuring(Bundle):
        @override
        def prepend_extension(self, builder: ContainerBuilder) -> None:
            builder.prepend_extension_config(HttpClientConfig, lambda _: _HTTP_CLIENT)
            builder.prepend_extension_config(
                GotenbergConfig,
                lambda _: GotenbergConfig(version="9.14.0", assets_directory=(str(assets),)),
            )
            if templated:
                builder.prepend_extension_config(
                    JinjaConfig, lambda _: JinjaConfig(default_path=str(_TEMPLATES), cache=False)
                )

    listed: dict[type[AnyBundle], dict[str, bool]] = {
        GotenbergBundle: {"all": True},
        Configuring: {"all": True},
    }
    if templated:
        listed[JinjaBundle] = {"all": True}
    return Kernel("xtr_gotenberg", env="test", bundles=listed, resources=())


def _asset(assets: Path, path: str) -> Path:
    """Write an asset at ``path`` under ``assets``; return where."""
    asset = assets / path
    asset.parent.mkdir(parents=True, exist_ok=True)
    _ = asset.write_bytes(b"asset")
    return asset


async def test_a_page_template_uploads_its_assets_and_links_them_by_name(tmp_path: Path) -> None:
    logo = _asset(tmp_path, "img/logo.png")
    font = _asset(tmp_path, "fonts/inter.woff2")
    bodies: list[Mapping[str, object]] = []

    def answer(_method: str, _url: str, options: RequestOptions) -> MockResponse:
        body = options.get("body")
        assert isinstance(body, Mapping)
        bodies.append(body)
        return MockResponse(b"%PDF-1.7")

    async with await _kernel(tmp_path, templated=True).boot() as booted:
        (await booted.container.get(MockHttpClient)).set_response_factory(answer)
        gotenberg = await booted.container.get(GotenbergInterface)
        html = gotenberg.pdf().html().content("jinja_invoice.html.j2", {"title": "Invoice 42"})
        _ = await html.generate()

    [body] = bodies
    page = (
        b'<style>@font-face { font-family: "Inter"; src: url("inter.woff2"); }</style>\n'
        b'<img src="logo.png" alt="logo">\n'
        b"<h1>Invoice 42</h1>"
    )
    # The page first, then its assets in the order the template uploaded them.
    assert body["files"] == (
        MultipartFile(page, "index.html"),
        MultipartFile(font, "inter.woff2"),
        MultipartFile(logo, "logo.png"),
    )


async def test_without_the_jinja_bundle_no_template_function_is_registered(
    tmp_path: Path,
) -> None:
    async with await _kernel(tmp_path, templated=False).boot() as booted:
        registered = booted.container.has(GotenbergJinjaExtension)

    assert not registered
