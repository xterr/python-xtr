"""``webauthn:dev:register`` stores a virtual authenticator's passkey and keeps its key, in dev."""

from __future__ import annotations

import json
import stat
from typing import TYPE_CHECKING, Final, cast, final

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from xtr_clock import MockClock
from xtr_console import ExitCode
from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import base64url

from tests.support.announcements import Announcements
from tests.support.dev_commands import Untouchable, dev_command_tester
from tests.support.dev_kernels import DevKernel
from tests.support.records import HANDLE, NOW, a_user_entity
from xtr_security_webauthn._fido2 import cose_es256_key
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.bundle import WebauthnConfig
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_console import CommandTester

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

pytestmark = pytest.mark.anyio

_COMMAND: Final = "webauthn:dev:register"
_RP_ID: Final = "example.test"


@final
class _Registry:
    """The stores, the announcements and the project a run of the command works in."""

    def __init__(self, project_dir: Path, *, environment: str = "dev", rp_id: str = _RP_ID) -> None:
        self.project_dir = project_dir
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.announcements = Announcements(FactorChangedEvent)
        self.tester: CommandTester = dev_command_tester(
            _COMMAND,
            {
                "kernel": DevKernel(project_dir, environment=environment),
                "config": WebauthnConfig(rp_id=rp_id),
                "user_entity_repository": self.entities,
                "credential_record_repository": self.records,
                "user_entity_generator": UserEntityGenerator(clock=MockClock(NOW)),
                "event_dispatcher": self.announcements.dispatcher,
                "clock": MockClock(NOW),
            },
        )

    @property
    def key_dir(self) -> Path:
        return self.project_dir / "var" / "dev" / "passkeys"

    def key_files(self) -> list[Path]:
        return sorted(self.key_dir.glob("*.json"))

    async def the_only_record(self, user: str = "ada") -> CredentialRecordInterface:
        entity = await self.entities.find_one_by_user_identifier("default", user)
        assert entity is not None
        (record,) = await self.records.find_all_for_user_entity(entity)
        return record


def _document(path: Path) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))


async def test_a_user_holding_none_is_stored_under_a_new_random_handle(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)

    code = await registry.tester.execute(["ada", "--display-name", "Ada Lovelace"])

    entity = await registry.entities.find_one_by_user_identifier("default", "ada")
    assert code == ExitCode.SUCCESS
    assert entity is not None
    assert len(entity.get_user_handle()) == 32
    assert entity.get_user_handle() != PLACEHOLDER_USER_HANDLE
    assert entity.get_display_name() == "Ada Lovelace"


async def test_the_record_is_what_a_device_bound_unattested_passkey_stores(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)

    _ = await registry.tester.execute(["ada", "--label", "My laptop"])

    record = await registry.the_only_record()
    assert record.get_rp_id() == _RP_ID
    assert record.get_attestation_format() == "none"
    assert record.get_attestation_type() is AttestationType.NONE
    assert (record.is_backup_eligible(), record.is_backed_up()) == (False, False)
    assert record.is_uv_initialized()
    assert record.is_discoverable()
    assert record.get_transports() == (AuthenticatorTransport.INTERNAL,)
    assert record.get_sign_count() == 0
    assert record.get_created_at() == NOW
    assert record.get_label() == "My laptop"
    assert len(record.get_credential_id()) == 32


async def test_the_key_file_is_the_owners_alone_and_holds_the_passkeys_key(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)

    _ = await registry.tester.execute(["ada", "--realm", "admin"])

    entity = await registry.entities.find_one_by_user_identifier("admin", "ada")
    assert entity is not None
    (record,) = await registry.records.find_all_for_user_entity(entity)
    (path,) = registry.key_files()
    document = _document(path)
    key = serialization.load_pem_private_key(str(document["private_key"]).encode(), None)
    assert isinstance(key, ec.EllipticCurvePrivateKey)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert path.name == f"ada-{record.get_credential_id().hex()}.json"
    assert cose_es256_key(key.public_key()) == record.get_public_key()
    assert document["credential_id"] == record.get_credential_id().hex()
    assert document["user_handle"] == base64url(entity.get_user_handle())
    assert (document["rp_id"], document["realm"], document["sign_count"]) == (_RP_ID, "admin", 0)


async def test_the_credential_id_and_the_key_file_are_printed_never_the_key(
    tmp_path: Path,
) -> None:
    registry = _Registry(tmp_path)

    _ = await registry.tester.execute(["ada"])

    record = await registry.the_only_record()
    (path,) = registry.key_files()
    display = "".join(registry.tester.display.split())
    assert base64url(record.get_credential_id()) in display
    assert "".join(str(path).split()) in display
    assert "PRIVATE KEY" not in registry.tester.display


async def test_a_second_registration_keeps_the_first_ones_file(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)
    _ = await registry.tester.execute(["ada"])
    (first,) = registry.key_files()
    kept = first.read_text(encoding="utf-8")

    _ = await registry.tester.execute(["ada"])

    assert len(registry.key_files()) == 2
    assert first.read_text(encoding="utf-8") == kept


async def test_a_stored_user_is_registered_under_their_handle_and_name(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)
    assert await registry.entities.save_user_entity(a_user_entity("ada", display_name="Ada"))

    _ = await registry.tester.execute(["ada", "--display-name", "Someone else"])

    record = await registry.the_only_record()
    entity = await registry.entities.find_one_by_user_identifier("default", "ada")
    assert record.get_user_handle() == HANDLE
    assert entity is not None
    assert entity.get_display_name() == "Ada"


async def test_the_passkey_is_announced_as_a_users_enrolled_factor(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)

    _ = await registry.tester.execute(["ada", "--realm", "admin"])

    (event,) = cast("list[FactorChangedEvent]", registry.announcements.events)
    assert event.get_user().get_user_identifier() == "ada"
    assert (event.get_realm(), event.get_kind(), event.get_change()) == (
        "admin",
        "passkey",
        "enrolled",
    )


@pytest.mark.parametrize("environment", ["prod", "test", "staging"])
async def test_outside_dev_it_refuses_before_reading_anything(
    tmp_path: Path, environment: str
) -> None:
    tester = dev_command_tester(
        _COMMAND,
        {
            "kernel": DevKernel(tmp_path, environment=environment),
            "config": WebauthnConfig(rp_id=_RP_ID),
            "user_entity_repository": Untouchable("user entity repository"),
            "credential_record_repository": Untouchable("credential record repository"),
            "user_entity_generator": Untouchable("user entity generator"),
            "event_dispatcher": Untouchable("event dispatcher"),
        },
    )

    code = await tester.execute(["ada"])

    assert code == ExitCode.FAILURE
    assert f'"{environment}"' in tester.display
    assert not (tmp_path / "var").exists()


async def test_an_empty_rp_id_is_refused_naming_the_setting(tmp_path: Path) -> None:
    registry = _Registry(tmp_path, rp_id="")

    code = await registry.tester.execute(["ada"])

    assert code == ExitCode.FAILURE
    assert '"rp_id"' in registry.tester.display
    assert await registry.entities.find_one_by_user_identifier("default", "ada") is None


@pytest.mark.parametrize("user", ["../ada", "a/b", "a\\b"])
async def test_an_identifier_holding_a_path_separator_is_refused(tmp_path: Path, user: str) -> None:
    registry = _Registry(tmp_path)

    code = await registry.tester.execute([user])

    assert code == ExitCode.FAILURE
    assert await registry.entities.find_one_by_user_identifier("default", user) is None
    assert not (tmp_path / "var").exists()


async def test_a_label_breaking_the_label_rules_is_refused(tmp_path: Path) -> None:
    registry = _Registry(tmp_path)

    code = await registry.tester.execute(["ada", "--label", "x" * 65])

    assert code == ExitCode.FAILURE
    assert await registry.entities.find_one_by_user_identifier("default", "ada") is None
