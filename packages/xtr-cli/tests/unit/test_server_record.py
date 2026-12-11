from __future__ import annotations

import json
from typing import cast

import pytest

from xtr_cli import ServerRecord


def _raw(**overrides: object) -> dict[str, object]:
    fields: dict[str, object] = {
        "pid": 4242,
        "project_dir": "/home/ada/shop",
        "entrypoint": "shop-web",
        "host": "127.0.0.1",
        "port": 8000,
    }
    fields.update(overrides)
    return fields


def test_a_complete_record_parses() -> None:
    record = ServerRecord.parse(_raw())

    assert record == ServerRecord(
        pid=4242, project_dir="/home/ada/shop", entrypoint="shop-web", host="127.0.0.1", port=8000
    )


def test_unknown_host_and_port_parse() -> None:
    record = ServerRecord.parse(_raw(host=None, port=None))

    assert record is not None
    assert record.host is None
    assert record.port is None


@pytest.mark.parametrize("pid", [0, -1, 1, True, "12", None, 1.5])
def test_a_pid_that_cannot_be_a_signal_target_is_refused(pid: object) -> None:
    assert ServerRecord.parse(_raw(pid=pid)) is None


@pytest.mark.parametrize("raw", ["", 3, None, []])
def test_anything_but_a_mapping_is_refused(raw: object) -> None:
    assert ServerRecord.parse(raw) is None


def test_a_missing_key_is_refused() -> None:
    raw = _raw()
    del raw["entrypoint"]

    assert ServerRecord.parse(raw) is None


@pytest.mark.parametrize("field", ["project_dir", "entrypoint"])
def test_an_empty_name_is_refused(field: str) -> None:
    assert ServerRecord.parse(_raw(**{field: ""})) is None


@pytest.mark.parametrize("host", [3, True, []])
def test_a_host_that_is_not_a_string_or_none_is_refused(host: object) -> None:
    assert ServerRecord.parse(_raw(host=host)) is None


@pytest.mark.parametrize("port", [0, 70000, True, "8000", 1.5])
def test_a_port_out_of_range_or_of_the_wrong_type_is_refused(port: object) -> None:
    assert ServerRecord.parse(_raw(port=port)) is None


def test_a_record_survives_its_own_json() -> None:
    record = ServerRecord(
        pid=4242, project_dir="/home/ada/shop", entrypoint="shop-web", host=None, port=None
    )

    assert ServerRecord.parse(cast("object", json.loads(record.as_json()))) == record


def test_a_worker_record_survives_its_own_json() -> None:
    record = ServerRecord(
        pid=4242,
        project_dir="/home/ada/shop",
        entrypoint="build",
        host=None,
        port=None,
        kind="worker",
        cmd=("npm", "run", "watch"),
    )

    assert ServerRecord.parse(cast("object", json.loads(record.as_json()))) == record


def test_a_record_without_a_kind_is_a_server() -> None:
    record = ServerRecord.parse(_raw())

    assert record is not None
    assert record.kind == "server"
    assert record.cmd is None


@pytest.mark.parametrize("kind", ["bogus", 3, True, None])
def test_an_unknown_kind_is_refused(kind: object) -> None:
    assert ServerRecord.parse(_raw(kind=kind)) is None


@pytest.mark.parametrize("cmd", [None, [], [3], "npm run watch"])
def test_a_worker_without_a_real_command_is_refused(cmd: object) -> None:
    assert ServerRecord.parse(_raw(kind="worker", entrypoint="build", cmd=cmd)) is None


def test_a_server_with_a_command_is_refused() -> None:
    assert ServerRecord.parse(_raw(cmd=["npm"])) is None
