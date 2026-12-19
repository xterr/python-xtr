from __future__ import annotations

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.testing import assert_zero_config
from xtr_event_dispatcher import EventDispatcherInterface
from xtr_http_kernel import ResponseEvent

from xtr_csp import PolicyContext, PolicyHeaders
from xtr_csp.bundle import CspBundle

pytestmark = pytest.mark.anyio

# Every listener the bundle can register, as the dispatcher names it.
OURS = (
    "write_content_security_policy",
    "ClickjackingListener",
    "ContentTypeListener",
    "ReferrerPolicyListener",
    "PermissionsPolicyListener",
    "CrossOriginIsolationListener",
)


def _kernel(package: str) -> Kernel:
    return Kernel(package, env="test", bundles={CspBundle: {"all": True}}, resources=(package,))


async def _registered(package: str) -> list[str]:
    """Return which of the bundle's listeners hear the response event, in the order they run."""
    async with await _kernel(package).boot() as booted:
        dispatcher = await booted.container.get(EventDispatcherInterface)
        listeners = [repr(listener) for listener in dispatcher.get_listeners(ResponseEvent)]
    return [name for listener in listeners for name in OURS if name in listener]


async def test_it_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(CspBundle)


async def test_with_no_configuration_no_listener_is_registered() -> None:
    assert await _registered("xtr_csp.bundle") == []


async def test_with_no_configuration_no_policy_is_held() -> None:
    async with await _kernel("xtr_csp.bundle").boot() as booted:
        assert not booted.container.has(PolicyHeaders)


async def test_the_policy_context_is_there_whatever_is_configured() -> None:
    async with await _kernel("xtr_csp.bundle").boot() as booted:
        assert booted.container.has(PolicyContext)


async def test_every_configured_header_gets_its_listener() -> None:
    assert sorted(await _registered("tests.fixtures.app_csp")) == sorted(OURS)


async def test_a_policy_alone_registers_the_policy_listener_alone() -> None:
    assert await _registered("tests.fixtures.app_csp_html") == ["write_content_security_policy"]


async def test_a_configured_policy_is_held() -> None:
    async with await _kernel("tests.fixtures.app_csp_html").boot() as booted:
        assert booted.container.has(PolicyHeaders)
