from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import pytest
from xtr_console import ApplicationTester, ExitCode

from tests.support import build_tester
from xtr_cli import ServerProcessChecker, ServerRecord, ServerRegistry

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


@pytest.fixture
def tester() -> ApplicationTester:
    return build_tester()


def _record(
    pid: int,
    project_dir: str,
    entrypoint: str = "shop-web",
    host: str | None = "127.0.0.1",
    port: int | None = 8000,
) -> ServerRecord:
    return ServerRecord(
        pid=pid, project_dir=project_dir, entrypoint=entrypoint, host=host, port=port
    )


def _ours(monkeypatch: pytest.MonkeyPatch, *, ours: bool) -> None:
    def answer(_self: ServerProcessChecker, _server_record: ServerRecord) -> bool:
        return ours

    monkeypatch.setattr(ServerProcessChecker, "is_our_server", answer)


async def test_nothing_running_says_so(tester: ApplicationTester) -> None:
    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "No servers running." in tester.display


async def test_every_projects_server_is_listed(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    ServerRegistry().write(_record(pid=102, project_dir=str(tmp_path / "b")))
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path / "a"), port=9000))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    for expected in ("Directory", "Address", "PID", "Entrypoint", "101", "102", "127.0.0.1:9000"):
        assert expected in tester.display
    assert tester.display.index("~/a") < tester.display.index("~/b")


async def test_the_home_is_shortened(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    ServerRegistry().write(_record(pid=101, project_dir=str(home / "shop")))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "~/shop" in tester.display
    assert str(home / "shop") not in tester.display


async def test_a_sibling_of_the_home_is_not_shortened(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path / "home-other" / "shop")))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert str(tmp_path / "home-other" / "shop") in tester.display


async def test_an_unknown_address_is_a_dash(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path), host=None, port=None))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "—" in tester.display


async def test_a_stale_record_is_deleted_and_not_listed(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=False)
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path)))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "No servers running." in tester.display
    assert ServerRegistry().read_all() == ()


async def test_markup_in_a_cell_is_shown_as_it_is(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path), entrypoint="shop[bold]:app"))

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "shop[bold]:app" in tester.display


async def test_windows_is_refused(
    tester: ApplicationTester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "win32")

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.FAILURE
    assert "server:list is supported on macOS and Linux only." in tester.display


def _our_workers(monkeypatch: pytest.MonkeyPatch, *, ours: bool) -> None:
    def answer(_self: ServerProcessChecker, _server_record: ServerRecord) -> bool:
        return ours

    monkeypatch.setattr(ServerProcessChecker, "is_our_worker", answer)


async def test_a_worker_is_listed_with_its_kind(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ours(monkeypatch, ours=True)
    _our_workers(monkeypatch, ours=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    ServerRegistry().write(_record(pid=101, project_dir=str(tmp_path / "shop")))
    ServerRegistry().write(
        ServerRecord(
            pid=102,
            project_dir=str(tmp_path / "shop"),
            entrypoint="messenger",
            host=None,
            port=None,
            kind="worker",
            cmd=("uv", "run", "shop", "messenger:consume", "async"),
        )
    )

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "Kind" in tester.display
    assert "messenger" in tester.display
    assert "102" in tester.display
    assert "—" in tester.display


async def test_a_stale_worker_record_is_deleted_and_not_listed(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _our_workers(monkeypatch, ours=False)
    ServerRegistry().write(
        ServerRecord(
            pid=102,
            project_dir=str(tmp_path),
            entrypoint="messenger",
            host=None,
            port=None,
            kind="worker",
            cmd=("uv", "run", "shop", "messenger:consume", "async"),
        )
    )

    code = await tester.execute(["server:list"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert "No servers running." in tester.display
    assert ServerRegistry().read_all() == ()
