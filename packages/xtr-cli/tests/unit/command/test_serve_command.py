from __future__ import annotations

import socket
import sys
from contextlib import contextmanager
from typing import TYPE_CHECKING, ClassVar, cast, final

import pytest
from xtr_console import ApplicationTester, ExitCode

from tests.support import FAKE_PID, build_tester, record_runs, write_project
from xtr_cli import ServerProcessChecker, ServerRecord, ServerRegistry
from xtr_cli.command import serve_command
from xtr_cli.subprocess_runner import NOT_FOUND

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sequence
    from pathlib import Path

pytestmark = pytest.mark.anyio

_SERVER = "import uvicorn\n"
_APP = "from fastapi import FastAPI\n\napp = FastAPI()\n"


@pytest.fixture
def tester() -> ApplicationTester:
    return build_tester()


def _web_project(directory: Path) -> Path:
    return write_project(
        directory, {"shop-web": "shop.web.__main__:main"}, {"src/shop/web/__main__.py": _SERVER}
    )


def _checker_answers(monkeypatch: pytest.MonkeyPatch, *, alive: bool) -> None:
    def answer(_self: ServerProcessChecker, _pid: int) -> bool:
        return alive

    monkeypatch.setattr(ServerProcessChecker, "alive", answer)


@contextmanager
def _busy_port() -> Generator[int]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as holder:
        holder.bind(("127.0.0.1", 0))
        yield cast("int", holder.getsockname()[1])


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return cast("int", probe.getsockname()[1])


def _local_config(project: Path, text: str) -> None:
    _ = (project / ".xtr.local.toml").write_text(text, encoding="utf-8")


async def test_serve_runs_the_web_script_in_the_project_reloading_by_default(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path / "shop")
    monkeypatch.chdir(project / "src" / "shop")

    code = await tester.execute(["serve"], interactive=False)

    assert code == ExitCode.SUCCESS
    assert runner.calls == [(("uv", "run", "shop-web"), project)]
    assert runner.environments == [{"WEB_RELOAD": "1"}]
    assert "WEB_RELOAD=1 uv run shop-web" in tester.display


async def test_host_port_and_no_reload_reach_the_script(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    port = _free_port()

    code = await tester.execute(
        [
            "serve",
            "--project-dir",
            str(project),
            "--host",
            "10.0.0.5",
            "--port",
            str(port),
            "--no-reload",
        ],
        interactive=False,
    )

    assert code == ExitCode.SUCCESS
    assert runner.environments == [{"WEB_HOST": "10.0.0.5", "WEB_PORT": str(port)}]


async def test_an_asgi_object_is_served_with_uvicorn(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = write_project(tmp_path, {}, {"src/shop/app.py": _APP})

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert runner.calls[0][0] == (
        "uv", "run", "uvicorn", "shop.app:app", "--host", "127.0.0.1", "--port", "8000", "--reload",
    )  # fmt: skip


async def test_a_dry_run_prints_the_command_and_runs_nothing(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path)), "--dry-run"], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert "Serving shop-web from" in tester.display
    assert runner.calls == []


async def test_the_entrypoint_option_wins_over_detection(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)

    code = await tester.execute(
        ["serve", "--project-dir", str(project), "--entrypoint", "shop.web.app:app"],
        interactive=False,
    )

    assert code == ExitCode.SUCCESS
    assert runner.calls[0][0][2:4] == ("uvicorn", "shop.web.app:app")


async def test_several_entry_points_are_asked_about(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = write_project(tmp_path, {}, {"a.py": _APP, "b.py": _APP})

    code = await tester.execute(["serve", "--project-dir", str(project)], inputs=["b:app"])

    assert code == ExitCode.SUCCESS
    assert runner.calls[0][0][3] == "b:app"


async def test_several_entry_points_with_no_question_possible_are_refused(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = write_project(tmp_path, {}, {"a.py": _APP, "b.py": _APP})

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert "several web entry points (a:app, b:app)" in tester.display
    assert runner.calls == []


async def test_nothing_to_serve_says_how_to_name_it(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    project = write_project(tmp_path, {"shop": "shop:main"}, {})

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert "pass --entrypoint" in tester.display


async def test_the_servers_exit_code_is_the_commands(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch, 3)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == 3


async def test_a_missing_uv_is_named(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch, NOT_FOUND)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == NOT_FOUND
    assert "uv is not on the PATH" in tester.display


async def test_a_port_out_of_range_is_refused(tester: ApplicationTester, tmp_path: Path) -> None:
    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path)), "--port", "70000"],
        interactive=False,
    )

    assert code == ExitCode.INVALID


async def test_serve_records_the_running_server(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=True)
    project = _web_project(tmp_path)

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert ServerRegistry().read_all() == (
        ServerRecord(
            pid=FAKE_PID, project_dir=str(project), entrypoint="shop-web", host=None, port=None
        ),
    )


async def test_the_record_is_removed_when_the_server_ends(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=False)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert ServerRegistry().read_all() == ()


async def test_the_asked_host_and_port_are_recorded(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=True)
    port = _free_port()

    code = await tester.execute(
        [
            "serve",
            "--project-dir",
            str(_web_project(tmp_path)),
            "--host",
            "10.0.0.5",
            "--port",
            str(port),
        ],
        interactive=False,
    )

    assert code == ExitCode.SUCCESS
    record = ServerRegistry().read_all()[0]
    assert (record.host, record.port) == ("10.0.0.5", port)


async def test_an_asgi_servers_default_address_is_recorded(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=True)
    project = write_project(tmp_path, {}, {"src/shop/app.py": _APP})

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert ServerRegistry().read_all() == (
        ServerRecord(
            pid=FAKE_PID,
            project_dir=str(project),
            entrypoint="shop.app:app",
            host="127.0.0.1",
            port=8000,
        ),
    )


async def test_a_dry_run_records_nothing(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path)), "--dry-run"], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert ServerRegistry().read_all() == ()


async def test_a_missing_uv_records_nothing(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch, NOT_FOUND)
    _checker_answers(monkeypatch, alive=False)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == NOT_FOUND
    assert ServerRegistry().read_all() == ()


async def test_a_registry_failure_warns_and_keeps_serving(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)

    def refuse(_self: ServerRegistry, _server_record: ServerRecord) -> None:
        raise OSError("read-only state directory")

    monkeypatch.setattr(ServerRegistry, "write", refuse)

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert "server:stop and server:list will not see it" in tester.display


async def test_windows_records_nothing(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    monkeypatch.setattr(sys, "platform", "win32")

    code = await tester.execute(
        ["serve", "--project-dir", str(_web_project(tmp_path))], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert len(runner.calls) == 1
    assert ServerRegistry().read_all() == ()


async def test_a_forced_config_port_that_is_busy_is_refused(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    with _busy_port() as busy:
        _local_config(project, f"[http]\nport = {busy}\n")

        code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert f"port {busy} is already in use" in tester.display
    assert runner.calls == []


async def test_a_preferred_config_port_scans_past_a_busy_one(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=True)
    project = _web_project(tmp_path)
    with _busy_port() as busy:
        _local_config(project, f"[http]\npreferred_port = {busy}\n")

        code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    record = ServerRegistry().read_all()[0]
    assert record.port is not None
    assert busy < record.port <= busy + 49


async def test_the_port_flag_wins_over_the_config(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    port = _free_port()
    _local_config(project, "[http]\nport = 9000\n")

    code = await tester.execute(
        ["serve", "--project-dir", str(project), "--port", str(port)], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert runner.environments == [{"WEB_PORT": str(port), "WEB_RELOAD": "1"}]


async def test_the_config_host_and_port_reach_the_script(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    port = _free_port()
    _local_config(project, f'[http]\nhost = "10.0.0.5"\nport = {port}\n')

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert runner.environments == [
        {"WEB_HOST": "10.0.0.5", "WEB_PORT": str(port), "WEB_RELOAD": "1"}
    ]


async def test_the_host_flag_wins_over_the_config(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _local_config(project, '[http]\nhost = "10.0.0.5"\n')

    code = await tester.execute(
        ["serve", "--project-dir", str(project), "--host", "10.0.0.9"], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert runner.environments[0]["WEB_HOST"] == "10.0.0.9"


async def test_an_empty_http_table_scans_from_the_default_port(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = record_runs(monkeypatch)
    _checker_answers(monkeypatch, alive=True)
    project = _web_project(tmp_path)
    _local_config(project, "[http]\n")

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    record = ServerRegistry().read_all()[0]
    assert record.port is not None
    assert 8000 <= record.port <= 8049


async def test_an_invalid_config_is_refused_by_name(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _local_config(project, "[http]\nbogus = 1\n")

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert "bogus" in tester.display
    assert runner.calls == []


async def test_a_config_port_reaches_an_asgi_entry_point(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    project = write_project(tmp_path, {}, {"src/shop/app.py": _APP})
    port = _free_port()
    _local_config(project, f"[http]\nport = {port}\n")

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert runner.calls[0][0][-3:-1] == ("--port", str(port))


@final
class _RecordingSupervisor:
    """Stands in for the supervisor, remembering what serve asked it to run."""

    built: ClassVar[list[_RecordingSupervisor]] = []
    fail_with: ClassVar[type[Exception] | None] = None

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.args = args
        self.kwargs = kwargs
        self.runs: list[tuple[tuple[str, ...], dict[str, str]]] = []
        _RecordingSupervisor.built.append(self)

    async def run(self, argv: Sequence[str], environment: Mapping[str, str]) -> int:
        self.runs.append((tuple(argv), dict(environment)))
        if _RecordingSupervisor.fail_with is not None:
            raise _RecordingSupervisor.fail_with
        return 0


@pytest.fixture
def supervisor_calls(monkeypatch: pytest.MonkeyPatch) -> list[_RecordingSupervisor]:
    _RecordingSupervisor.built = []
    _RecordingSupervisor.fail_with = None
    monkeypatch.setattr(serve_command, "WorkerSupervisor", _RecordingSupervisor)
    return _RecordingSupervisor.built


def _worker_config(project: Path) -> None:
    _local_config(
        project,
        f'[workers.sleeper]\ncmd = ["{sys.executable}", "-c", "import time; time.sleep(30)"]\n',
    )


async def test_workers_run_under_supervision(
    tester: ApplicationTester,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    supervisor_calls: list[_RecordingSupervisor],
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _worker_config(project)

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert runner.calls == []
    assert len(supervisor_calls) == 1
    assert supervisor_calls[0].runs[0][0] == ("uv", "run", "shop-web")


async def test_the_no_workers_flag_skips_the_supervisor(
    tester: ApplicationTester,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    supervisor_calls: list[_RecordingSupervisor],
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _worker_config(project)

    code = await tester.execute(
        ["serve", "--project-dir", str(project), "--no-workers"], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert supervisor_calls == []
    assert len(runner.calls) == 1


async def test_no_workers_in_the_config_skips_the_supervisor(
    tester: ApplicationTester,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    supervisor_calls: list[_RecordingSupervisor],
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _local_config(
        project,
        f'no_workers = true\n\n[workers.sleeper]\ncmd = ["{sys.executable}", "-c", "pass"]\n',
    )

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.SUCCESS
    assert supervisor_calls == []
    assert len(runner.calls) == 1


async def test_windows_with_workers_is_refused(
    tester: ApplicationTester, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = record_runs(monkeypatch)
    monkeypatch.setattr(sys, "platform", "win32")
    project = _web_project(tmp_path)
    _worker_config(project)

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == ExitCode.FAILURE
    assert "workers are supported on macOS and Linux only." in tester.display
    assert runner.calls == []


async def test_a_dry_run_with_workers_prints_and_runs_nothing(
    tester: ApplicationTester,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    supervisor_calls: list[_RecordingSupervisor],
) -> None:
    runner = record_runs(monkeypatch)
    project = _web_project(tmp_path)
    _worker_config(project)

    code = await tester.execute(
        ["serve", "--project-dir", str(project), "--dry-run"], interactive=False
    )

    assert code == ExitCode.SUCCESS
    assert "worker" in tester.display
    assert supervisor_calls == []
    assert runner.calls == []


@pytest.mark.usefixtures("supervisor_calls")
async def test_a_missing_uv_on_the_supervisor_path_is_named(
    tester: ApplicationTester,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _ = record_runs(monkeypatch)
    _RecordingSupervisor.fail_with = FileNotFoundError
    project = _web_project(tmp_path)
    _worker_config(project)

    code = await tester.execute(["serve", "--project-dir", str(project)], interactive=False)

    assert code == NOT_FOUND
    assert "uv is not on the PATH" in tester.display
