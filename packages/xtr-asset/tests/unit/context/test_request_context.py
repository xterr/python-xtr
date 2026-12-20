from __future__ import annotations

import pytest
from xtr_dependency_injection import Kernel, unit_of_work

from tests.support.serving import serving
from xtr_asset import NullContext, RequestContext

pytestmark = pytest.mark.anyio

# Unlike every connection served below: a test that reads it proves the fallback answered.
FALLBACK = NullContext("/console", secure=True)


def _connection(**entries: object) -> dict[str, object]:
    return {"type": "http", "scheme": "http", "path": "/", "headers": [], **entries}


async def test_the_base_path_is_the_root_path_of_the_request_being_served() -> None:
    async with serving(_connection(root_path="/shop")):
        base_path = await RequestContext(FALLBACK).base_path()

    assert base_path == "/shop"


async def test_inside_a_mounted_application_the_base_path_is_where_the_application_is_served() -> (
    None
):
    async with serving(_connection(app_root_path="/shop", root_path="/shop/admin")):
        base_path = await RequestContext(FALLBACK).base_path()

    assert base_path == "/shop"


async def test_a_request_served_at_the_root_has_an_empty_base_path() -> None:
    async with serving(_connection()):
        base_path = await RequestContext(FALLBACK).base_path()

    assert base_path == ""


async def test_a_request_served_over_https_is_secure() -> None:
    async with serving(_connection(scheme="https")):
        secure = await RequestContext(NullContext("", secure=False)).is_secure()

    assert secure is True


async def test_a_socket_served_over_tls_is_secure() -> None:
    async with serving(_connection(type="websocket", scheme="wss")):
        secure = await RequestContext(NullContext("", secure=False)).is_secure()

    assert secure is True


async def test_a_request_served_over_plain_http_is_not_secure() -> None:
    async with serving(_connection(scheme="http")):
        secure = await RequestContext(FALLBACK).is_secure()

    assert secure is False


async def test_a_request_whose_connection_was_never_published_falls_back() -> None:
    async with serving(_connection(root_path="/shop", scheme="http"), published=False):
        context = RequestContext(FALLBACK)
        read = (await context.base_path(), await context.is_secure())

    assert read == ("/console", True)


async def test_inside_a_unit_of_work_with_no_request_it_falls_back_without_raising() -> None:
    kernel = Kernel(__name__, env="test", bundles={}, resources=())

    async with await kernel.boot() as booted, unit_of_work(booted.container):
        context = RequestContext(FALLBACK)
        read = (await context.base_path(), await context.is_secure())

    assert read == ("/console", True)


async def test_outside_any_unit_of_work_it_falls_back() -> None:
    context = RequestContext(FALLBACK)

    read = (await context.base_path(), await context.is_secure())

    assert read == ("/console", True)
