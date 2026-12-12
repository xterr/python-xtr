"""``webauthn:dev:assert`` answers a sign-in's options with a dev passkey, in dev alone."""

from __future__ import annotations

import hashlib
import io
import json
import stat
import sys
from typing import TYPE_CHECKING, Final, cast, final

import pytest
from xtr_clock import MockClock
from xtr_console import CommandTester, ExitCode
from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.util import base64url, decoded_base64url

from tests.support.dev_commands import Untouchable, dev_command_tester
from tests.support.dev_kernels import DevKernel
from tests.support.records import NOW
from xtr_security_webauthn._fido2 import verify_signature
from xtr_security_webauthn.bundle import WebauthnConfig
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "webauthn:dev:assert"
_RP_ID: Final = "example.test"
_CHALLENGE: Final = base64url(b"\x5a" * 32)


@final
class _Device:
    """A project holding dev passkeys, registered through the dev command, and stores."""

    def __init__(self, project_dir: Path) -> None:
        self.project_dir = project_dir
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.tester: CommandTester = dev_command_tester(
            _COMMAND,
            {"kernel": DevKernel(project_dir), "config": WebauthnConfig(rp_id=_RP_ID)},
        )

    async def register(
        self, user: str = "ada", realm: str = "default"
    ) -> CredentialRecordInterface:
        registering = dev_command_tester(
            "webauthn:dev:register",
            {
                "kernel": DevKernel(self.project_dir),
                "config": WebauthnConfig(rp_id=_RP_ID),
                "user_entity_repository": self.entities,
                "credential_record_repository": self.records,
                "user_entity_generator": UserEntityGenerator(clock=MockClock(NOW)),
                "event_dispatcher": EventDispatcher(),
                "clock": MockClock(NOW),
            },
        )
        assert await registering.execute([user, "--realm", realm]) == ExitCode.SUCCESS
        entity = await self.entities.find_one_by_user_identifier(realm, user)
        assert entity is not None
        return (await self.records.find_all_for_user_entity(entity))[-1]

    def options_file(self, document: object) -> str:
        path = self.project_dir / "options.json"
        _ = path.write_text(json.dumps(document), encoding="utf-8")
        return str(path)

    async def answer(self, *args: str, allowed: tuple[bytes, ...] = ()) -> dict[str, object]:
        options = self.options_file(_options(*allowed))
        code = await self.tester.execute(["ada", "--options", options, *args])
        assert code == ExitCode.SUCCESS, self.tester.display
        return cast("dict[str, object]", json.loads(self.tester.display))

    def key_file_of(self, record: CredentialRecordInterface, user: str = "ada") -> Path:
        name = f"{user}-{record.get_credential_id().hex()}.json"
        return self.project_dir / "var" / "dev" / "passkeys" / name


def _options(*allowed: bytes) -> dict[str, object]:
    return {
        "challenge": _CHALLENGE,
        "allowCredentials": [{"type": "public-key", "id": base64url(each)} for each in allowed],
        "userVerification": "preferred",
    }


def _response(answer: dict[str, object]) -> dict[str, bytes]:
    members = cast("dict[str, str]", answer["response"])
    decoded = {name: decoded_base64url(value) for name, value in members.items()}
    assert all(value is not None for value in decoded.values())
    return cast("dict[str, bytes]", decoded)


def _client_data(answer: dict[str, object]) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(_response(answer)["clientDataJSON"]))


async def test_the_signature_verifies_against_the_stored_public_key(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    record = await device.register()

    answer = await device.answer()

    response = _response(answer)
    signed = response["authenticatorData"] + hashlib.sha256(response["clientDataJSON"]).digest()
    assert verify_signature(record.get_public_key(), signed, response["signature"])


async def test_the_answer_is_the_whole_credential_the_check_path_takes(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    record = await device.register()

    answer = await device.answer()

    credential_id = base64url(record.get_credential_id())
    assert (answer["id"], answer["rawId"], answer["type"]) == (
        credential_id,
        credential_id,
        "public-key",
    )
    assert answer["clientExtensionResults"] == {}
    assert _response(answer)["userHandle"] == record.get_user_handle()


async def test_the_client_data_answers_the_challenge_from_the_rp_ids_origin(
    tmp_path: Path,
) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    answer = await device.answer()

    assert _client_data(answer) == {
        "type": "webauthn.get",
        "challenge": _CHALLENGE,
        "origin": f"https://{_RP_ID}",
        "crossOrigin": False,
    }


async def test_an_origin_given_is_the_one_the_client_data_names(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    answer = await device.answer("--origin", "https://app.example.test:8443")

    assert _client_data(answer)["origin"] == "https://app.example.test:8443"


async def test_the_authenticator_data_is_the_rp_ids_with_the_user_verified(
    tmp_path: Path,
) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    data = _response(await device.answer())["authenticatorData"]

    assert data[:32] == hashlib.sha256(_RP_ID.encode()).digest()
    assert data[32] == 0x01 | 0x04


async def test_no_uv_leaves_the_user_present_alone(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    data = _response(await device.answer("--no-uv"))["authenticatorData"]

    assert data[32] == 0x01


async def test_the_counter_rises_at_each_answer_and_is_kept(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    record = await device.register()

    first = _response(await device.answer())["authenticatorData"]
    second = _response(await device.answer())["authenticatorData"]

    path = device.key_file_of(record)
    kept = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    assert int.from_bytes(first[33:37], "big") == 1
    assert int.from_bytes(second[33:37], "big") == 2
    assert kept["sign_count"] == 2
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


async def test_the_passkey_the_options_allow_is_the_one_answering(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()
    second = await device.register()

    answer = await device.answer(allowed=(b"\x01" * 32, second.get_credential_id()))

    assert answer["id"] == base64url(second.get_credential_id())


async def test_options_allowing_no_passkey_kept_here_are_refused(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    code = await device.tester.execute(
        ["ada", "--options", device.options_file(_options(b"\x01" * 32))]
    )

    assert code == ExitCode.FAILURE
    assert "allow no passkey" in " ".join(device.tester.display.split())


async def test_with_any_allowed_two_passkeys_of_the_user_are_refused(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()
    _ = await device.register()

    code = await device.tester.execute(["ada", "--options", device.options_file(_options())])

    assert code == ExitCode.FAILURE
    assert "several passkeys" in " ".join(device.tester.display.split())


async def test_a_user_holding_no_passkey_here_is_refused(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register(user="bob")

    code = await device.tester.execute(["ada", "--options", device.options_file(_options())])

    assert code == ExitCode.FAILURE
    assert "webauthn:dev:register" in device.tester.display


async def test_a_passkey_of_another_realm_does_not_answer(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register(realm="admin")

    code = await device.tester.execute(["ada", "--options", device.options_file(_options())])

    assert code == ExitCode.FAILURE


async def test_the_passkey_of_a_user_named_alike_does_not_answer(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register(user="ada-x")

    code = await device.tester.execute(["ada", "--options", device.options_file(_options())])

    assert code == ExitCode.FAILURE


async def test_the_options_are_read_from_standard_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    device = _Device(tmp_path)
    record = await device.register()
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_options())))

    code = await device.tester.execute(["ada", "--options", "-"])

    answer = cast("dict[str, object]", json.loads(device.tester.display))
    assert code == ExitCode.SUCCESS
    assert answer["id"] == base64url(record.get_credential_id())


@pytest.mark.parametrize(
    "document",
    [
        "not json",
        "[]",
        json.dumps({"allowCredentials": []}),
        json.dumps({"challenge": "not base64url!"}),
        json.dumps({"challenge": _CHALLENGE, "allowCredentials": [{"type": "public-key"}]}),
        json.dumps({"challenge": _CHALLENGE, "allowCredentials": "all"}),
    ],
)
async def test_malformed_options_are_refused(tmp_path: Path, document: str) -> None:
    device = _Device(tmp_path)
    _ = await device.register()
    path = tmp_path / "options.json"
    _ = path.write_text(document, encoding="utf-8")

    code = await device.tester.execute(["ada", "--options", str(path)])

    assert code == ExitCode.FAILURE
    assert "options document" in " ".join(device.tester.display.split())


async def test_an_options_file_that_is_not_there_is_refused(tmp_path: Path) -> None:
    device = _Device(tmp_path)

    code = await device.tester.execute(["ada", "--options", str(tmp_path / "missing.json")])

    assert code == ExitCode.FAILURE


async def test_the_private_key_is_never_printed(tmp_path: Path) -> None:
    device = _Device(tmp_path)
    _ = await device.register()

    _ = await device.answer()

    assert "PRIVATE KEY" not in device.tester.display


@pytest.mark.parametrize("environment", ["prod", "test"])
async def test_outside_dev_it_refuses_before_reading_anything(
    tmp_path: Path, environment: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", Untouchable("standard input"))
    tester = dev_command_tester(
        _COMMAND,
        {
            "kernel": DevKernel(tmp_path, environment=environment),
            "config": WebauthnConfig(rp_id=_RP_ID),
        },
    )

    code = await tester.execute(["ada", "--options", "-"])

    assert code == ExitCode.FAILURE
    assert f'"{environment}"' in tester.display


async def test_an_empty_rp_id_is_refused_naming_the_setting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", Untouchable("standard input"))
    tester = dev_command_tester(
        _COMMAND, {"kernel": DevKernel(tmp_path), "config": WebauthnConfig()}
    )

    code = await tester.execute(["ada", "--options", "-"])

    assert code == ExitCode.FAILURE
    assert '"rp_id"' in tester.display
