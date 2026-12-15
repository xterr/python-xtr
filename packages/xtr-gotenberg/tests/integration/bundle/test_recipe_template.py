"""The configuration the recipe writes boots, and makes documents through GOTENBERG_DSN."""

from __future__ import annotations

import string
import sys
from importlib.resources import files
from typing import TYPE_CHECKING, Final

import pytest
from xtr_dependency_injection import Kernel
from xtr_http_client import MockHttpClient, MockResponse

from xtr_gotenberg import GotenbergInterface
from xtr_gotenberg.bundle import GotenbergBundle
from xtr_gotenberg.processor import InMemoryProcessor

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_http_client_contracts import RequestOptions

pytestmark = pytest.mark.anyio

_APP: Final = "gotenberg_recipe_app"
_PDF: Final = b"%PDF-1.7 the invoice"
# Where the application's own HTTP client configuration would answer from the network; the
# test answers from the mock transport instead, as an application's test configuration may.
_MOCKED_HTTP_CLIENT: Final = '''"""The HTTP client, answering from the mock transport."""

from xtr_dependency_injection import configure
from xtr_http_client.bundle import HttpClientConfig


@configure
def http_client() -> HttpClientConfig:
    return HttpClientConfig(mock_response_factory=True)
'''


def _application(root: Path) -> None:
    """Lay out an application holding the module the recipe writes, as the recipe writes it."""
    template = files("xtr_gotenberg").joinpath("recipe/files/config/gotenberg.py.tmpl")
    packages = root / _APP / "config" / "packages"
    packages.mkdir(parents=True)
    for package in (root / _APP, root / _APP / "config", packages):
        _ = (package / "__init__.py").write_text("", encoding="utf-8")
    written = string.Template(template.read_text(encoding="utf-8")).substitute(app=_APP)
    _ = (packages / "gotenberg.py").write_text(written, encoding="utf-8")
    _ = (packages / "http_client.py").write_text(_MOCKED_HTTP_CLIENT, encoding="utf-8")


async def test_the_written_configuration_makes_a_document_through_the_server_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _application(tmp_path)
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    requested: list[str] = []
    answers = [MockResponse(b"9.14.0"), MockResponse(_PDF)]

    def answer(_method: str, url: str, _options: RequestOptions) -> MockResponse:
        requested.append(url)
        return answers.pop(0)

    kernel = Kernel(
        _APP,
        env="test",
        bundles={GotenbergBundle: {"all": True}},
        environ={"GOTENBERG_DSN": "http://gotenberg.test:3000"},
    )

    async with await kernel.boot() as booted:
        (await booted.container.get(MockHttpClient)).set_response_factory(answer)
        gotenberg = await booted.container.get(GotenbergInterface)
        result = await (
            gotenberg.pdf().html().content_raw("<h1>Invoice</h1>").processor(InMemoryProcessor())
        ).generate()
        document = await result.process()

    assert (document, requested) == (
        _PDF,
        [
            "http://gotenberg.test:3000/version",
            "http://gotenberg.test:3000/forms/chromium/convert/html",
        ],
    )
