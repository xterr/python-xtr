from __future__ import annotations

from xtr_cli import WorkerConfig


def test_a_worker_holds_its_name_command_and_watches() -> None:
    worker = WorkerConfig(name="build", cmd=("npm", "run", "watch"), watch=("src",))

    assert (worker.name, worker.cmd, worker.watch) == ("build", ("npm", "run", "watch"), ("src",))
