"""A passkey the dev commands register signs in through the served paths, as a browser's does.

``webauthn:dev:register`` stores the passkey in the application's stores; the
options path answers a sign-in's options; ``webauthn:dev:assert`` answers them;
the check path signs the user in — the loop a developer runs with curl.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_clock import MockClock
from xtr_console import ExitCode
from xtr_event_dispatcher import EventDispatcher

from tests.support.dev_commands import dev_command_tester
from tests.support.dev_kernels import DevKernel
from tests.support.records import NOW
from tests.support.served_passkeys import CHECK, Stores, json_of, options, serving
from xtr_security_webauthn.bundle import WebauthnConfig
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

_RP_ID = "testserver"
"""The RP id the served fixture's passkeys are made for."""


async def _registered(stores: Stores, project_dir: Path) -> None:
    tester = dev_command_tester(
        "webauthn:dev:register",
        {
            "kernel": DevKernel(project_dir),
            "config": WebauthnConfig(rp_id=_RP_ID),
            "user_entity_repository": stores.entities,
            "credential_record_repository": stores.records,
            "user_entity_generator": UserEntityGenerator(clock=MockClock(NOW)),
            "event_dispatcher": EventDispatcher(),
            "clock": MockClock(NOW),
        },
    )
    assert await tester.execute(["ada"]) == ExitCode.SUCCESS


async def _asserted(document: dict[str, object], project_dir: Path, *args: str) -> object:
    path = project_dir / "options.json"
    _ = path.write_text(json.dumps(document), encoding="utf-8")
    tester = dev_command_tester(
        "webauthn:dev:assert",
        {"kernel": DevKernel(project_dir), "config": WebauthnConfig(rp_id=_RP_ID)},
    )
    assert await tester.execute(["ada", "--options", str(path), *args]) == ExitCode.SUCCESS
    return cast("object", json.loads(tester.display))


async def test_a_dev_passkey_signs_its_user_in_usernameless(tmp_path: Path) -> None:
    stores = Stores()
    await _registered(stores, tmp_path)
    async with serving(stores) as client:
        answer = await client.post(CHECK, json=await _asserted(await options(client), tmp_path))
        me = json_of(await client.get("/me"))

    assert answer.status_code == 200, answer.text
    assert me["user"] == "ada"
    assert me["proofs"] == ["mfa", "pop", "user"]


async def test_a_dev_passkey_answering_presence_alone_proves_no_second_factor(
    tmp_path: Path,
) -> None:
    stores = Stores()
    await _registered(stores, tmp_path)
    async with serving(stores) as client:
        asserted = await _asserted(await options(client, {"username": "ada"}), tmp_path, "--no-uv")
        answer = await client.post(CHECK, json=asserted)
        me = json_of(await client.get("/me"))

    assert answer.status_code == 200, answer.text
    assert "mfa" not in cast("list[str]", me["proofs"])
