"""Fixtures of the live suite: the Gotenberg server at GOTENBERG_URL, and what is sent to it.

Every fixture is set up once per run, on the one event loop every live test runs on, and only
when a live test asks for it: without GOTENBERG_URL every live test is skipped, so none is.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from xtr_http_client import HttpxHttpClient

from tests.live.callback_server import CallbackServer
from tests.live.marks import GOTENBERG_URL
from tests.live.samples import PAGE, Samples, make_samples
from xtr_gotenberg import Gotenberg, GotenbergPdf, GotenbergScreenshot
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.client import GotenbergClient
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.version import CheckedVersionFetcher, HttpVersionFetcher
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterator

    from xtr_gotenberg import GotenbergInterface

_PAGE_PATH = "/page.html"


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    # Session-wide, so the client and the samples made once live on the loop each test runs on.
    return "asyncio"


@pytest.fixture(scope="session")
async def gotenberg() -> AsyncIterator[GotenbergInterface]:
    """Gotenberg at GOTENBERG_URL, reached through the HTTP client an application would use.

    Built by hand, with no configured default, webhook or asset directory: the builders are
    what is under test, sending exactly what each test sets.
    """
    async with HttpxHttpClient({"base_uri": GOTENBERG_URL}) as http_client:
        client = GotenbergClient(http_client)
        version_fetcher = CheckedVersionFetcher(HttpVersionFetcher(client))
        webhook_configuration_registry = WebhookConfigurationRegistry({})
        asset_base_dir_formatter = AssetBaseDirFormatter(Path(), ())
        builder_configurator = BuilderConfigurator({})
        yield Gotenberg(
            GotenbergPdf(
                client,
                version_fetcher,
                webhook_configuration_registry,
                asset_base_dir_formatter,
                None,
                builder_configurator,
            ),
            GotenbergScreenshot(
                client,
                version_fetcher,
                webhook_configuration_registry,
                asset_base_dir_formatter,
                None,
                builder_configurator,
            ),
            client,
        )


@pytest.fixture(scope="session")
def callback_server() -> Iterator[CallbackServer]:
    """The server the Gotenberg container loads pages from and delivers webhooks to."""
    with CallbackServer({_PAGE_PATH: PAGE.encode()}) as server:
        yield server


@pytest.fixture(scope="session")
async def samples(
    gotenberg: GotenbergInterface,
    callback_server: CallbackServer,
    tmp_path_factory: pytest.TempPathFactory,
) -> Samples:
    """The documents the live tests send, made once."""
    return await make_samples(
        gotenberg, tmp_path_factory.mktemp("samples"), callback_server.url(_PAGE_PATH)
    )
