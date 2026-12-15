from __future__ import annotations

from typing import Annotated

import pytest
from xtr_dependency_injection import Target
from xtr_http_client import MockHttpClient, MockResponse
from xtr_http_client_contracts import HttpClientInterface
from xtr_jinja import TemplateRendererInterface

from xtr_gotenberg import GotenbergPdf
from xtr_gotenberg.bundle import GotenbergConfig
from xtr_gotenberg.bundle._factories import (
    checked_version_fetcher,
    facade_factory,
    gotenberg_client_factory,
    missing_gotenberg_client_factory,
)
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.exception import GotenbergRuntimeError
from xtr_gotenberg.value_object import Version


def test_the_client_is_asked_for_the_scoped_http_client_named() -> None:
    factory = gotenberg_client_factory("pdf")

    assert factory.__annotations__["http_client"] == Annotated[HttpClientInterface, Target("pdf")]


def test_without_its_scoped_http_client_the_client_is_refused_naming_it_and_the_variable() -> None:
    with pytest.raises(GotenbergRuntimeError, match=r'"pdf".*GOTENBERG_DSN'):
        _ = missing_gotenberg_client_factory("pdf")()


@pytest.mark.anyio
async def test_a_configured_version_is_checked_without_asking_the_server() -> None:
    http_client = MockHttpClient(MockResponse(b"9.13.0"), base_uri="http://gotenberg:3000/")
    config = GotenbergConfig(version="9.14.0")

    version = await checked_version_fetcher(config, GotenbergClient(http_client), None).get()

    assert (version, http_client.get_requests_count()) == (Version(9, 14, 0), 0)


@pytest.mark.anyio
async def test_without_a_configured_version_the_server_is_asked() -> None:
    http_client = MockHttpClient(MockResponse(b"9.13.0"), base_uri="http://gotenberg:3000/")

    version = await checked_version_fetcher(
        GotenbergConfig(), GotenbergClient(http_client), None
    ).get()

    assert version == Version(9, 13, 0)


def test_a_templated_facade_is_handed_the_template_renderer() -> None:
    factory = facade_factory(GotenbergPdf, templated=True)

    assert factory.__annotations__["template_renderer"] is TemplateRendererInterface


def test_a_facade_without_templates_asks_for_no_renderer() -> None:
    assert "template_renderer" not in facade_factory(GotenbergPdf, templated=False).__annotations__
