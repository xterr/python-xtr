from __future__ import annotations

import json
import stat
from typing import TYPE_CHECKING

from xtr_cli import ServerRecord, ServerRegistry

if TYPE_CHECKING:
    from pathlib import Path

    import pytest


def _record(pid: int = 4242, project_dir: str = "/home/ada/shop") -> ServerRecord:
    return ServerRecord(
        pid=pid, project_dir=project_dir, entrypoint="shop-web", host="127.0.0.1", port=8000
    )


def test_a_written_record_is_read_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()

    registry.write(_record())

    assert registry.read_all() == (_record(),)
    assert (registry.directory / "4242.json").is_file()


def test_the_directory_and_the_record_are_private(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()

    registry.write(_record())

    assert stat.S_IMODE(registry.directory.stat().st_mode) == 0o700
    assert stat.S_IMODE((registry.directory / "4242.json").stat().st_mode) == 0o600


def test_no_temporary_file_is_left_behind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()

    registry.write(_record())

    assert sorted(file.name for file in registry.directory.iterdir()) == ["4242.json"]


def test_an_absolute_xdg_state_home_is_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "custom"))

    assert ServerRegistry().directory == tmp_path / "custom" / "xtr" / "servers"


def test_an_empty_xdg_state_home_falls_back_to_the_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", "")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    assert ServerRegistry().directory == tmp_path / "home" / ".local" / "state" / "xtr" / "servers"


def test_a_relative_xdg_state_home_falls_back_to_the_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", "relative/path")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    assert ServerRegistry().directory == tmp_path / "home" / ".local" / "state" / "xtr" / "servers"


def test_the_default_is_under_the_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))

    assert ServerRegistry().directory == tmp_path / "home" / ".local" / "state" / "xtr" / "servers"


def test_the_directory_is_read_at_call_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry = ServerRegistry()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "first"))
    first = registry.directory

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "second"))

    assert first != registry.directory


def test_invalid_json_files_are_skipped_and_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()
    registry.write(_record())
    broken = registry.directory / "99.json"
    _ = broken.write_text("{not json", encoding="utf-8")

    assert registry.read_all() == (_record(),)
    assert not broken.exists()


def test_wrong_shape_files_are_skipped_and_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()
    wrong = registry.directory / "99.json"
    _ = wrong.parent.mkdir(parents=True, exist_ok=True)
    _ = wrong.write_text(json.dumps({"pid": 0}), encoding="utf-8")

    assert registry.read_all() == ()
    assert not wrong.exists()


def test_a_missing_directory_reads_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "never-written"))

    assert ServerRegistry().read_all() == ()


def test_remove_is_missing_ok(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()
    registry.write(_record())

    registry.remove(4242)
    registry.remove(4242)

    assert registry.read_all() == ()


def test_records_are_sorted_by_directory_then_pid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    registry = ServerRegistry()
    registry.write(_record(pid=7, project_dir="/z"))
    registry.write(_record(pid=3, project_dir="/a"))
    registry.write(_record(pid=2, project_dir="/a"))

    assert [(one.project_dir, one.pid) for one in registry.read_all()] == [
        ("/a", 2),
        ("/a", 3),
        ("/z", 7),
    ]
