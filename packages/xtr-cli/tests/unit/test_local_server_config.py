from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support import write_project
from xtr_cli import LocalServerConfig, WorkerConfig
from xtr_cli.exception import CliError, InvalidLocalConfigError

if TYPE_CHECKING:
    from pathlib import Path


def _config(directory: Path, text: str) -> None:
    _ = (directory / ".xtr.local.toml").write_text(text, encoding="utf-8")


def test_no_file_means_the_defaults(tmp_path: Path) -> None:
    config = LocalServerConfig.load(tmp_path)

    assert config == LocalServerConfig(
        port=None, preferred_port=None, host=None, no_workers=False, workers=(), http_present=False
    )


def test_a_full_config_parses_exactly(tmp_path: Path) -> None:
    _config(
        tmp_path,
        """
no_workers = true

[http]
port = 9000
preferred_port = 9100
host = "10.0.0.5"

[workers.build]
cmd = ["npm", "run", "watch"]
watch = ["src", "assets"]
""",
    )

    config = LocalServerConfig.load(tmp_path)

    assert config == LocalServerConfig(
        port=9000,
        preferred_port=9100,
        host="10.0.0.5",
        no_workers=True,
        workers=(WorkerConfig(name="build", cmd=("npm", "run", "watch"), watch=("src", "assets")),),
        http_present=True,
    )


def test_an_empty_http_table_counts_as_present(tmp_path: Path) -> None:
    _config(tmp_path, "[http]\n")

    config = LocalServerConfig.load(tmp_path)

    assert config.http_present is True
    assert config.port is None
    assert config.preferred_port is None


def test_a_worker_without_watch_gets_none(tmp_path: Path) -> None:
    _config(tmp_path, '[workers.build]\ncmd = ["true"]\n')

    assert LocalServerConfig.load(tmp_path).workers == (
        WorkerConfig(name="build", cmd=("true",), watch=()),
    )


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("bogus = 1\n", "bogus"),
        ("[http]\nbogus = 1\n", "bogus"),
        ('[workers.build]\ncmd = ["true"]\nbogus = 1\n', "bogus"),
        ("[http]\nport = 70000\n", "port"),
        ("[http]\nport = true\n", "port"),
        ('[http]\nport = "8000"\n', "port"),
        ("[http]\npreferred_port = 0\n", "preferred_port"),
        ('[http]\nhost = ""\n', "host"),
        ("[http]\nhost = 3\n", "host"),
        ('no_workers = "yes"\n', "no_workers"),
        ("workers = 3\n", "workers"),
        ("[workers]\nbuild = 3\n", "build"),
        ("[workers.build]\ncmd = []\n", "cmd"),
        ('[workers.build]\ncmd = "true"\n', "cmd"),
        ("[workers.build]\ncmd = [3]\n", "cmd"),
        ('[workers.build]\ncmd = ["true"]\nwatch = "src"\n', "watch"),
        ('[workers.build]\ncmd = ["true"]\nwatch = [3]\n', "watch"),
        ('[workers.build]\nwatch = ["src"]\n', "cmd"),
        ("[workers.unknown_preset]\n", "unknown_preset"),
        ("[http\n", "read"),
    ],
)
def test_an_invalid_config_is_refused_by_name(tmp_path: Path, text: str, named: str) -> None:
    _config(tmp_path, text)

    with pytest.raises(InvalidLocalConfigError) as caught:
        _ = LocalServerConfig.load(tmp_path)

    assert named in str(caught.value)
    assert ".xtr.local.toml" in str(caught.value)
    assert isinstance(caught.value, CliError)


def test_the_docker_compose_preset_expands(tmp_path: Path) -> None:
    _config(tmp_path, "[workers.docker_compose]\n")

    worker = LocalServerConfig.load(tmp_path).workers[0]

    assert worker.name == "docker_compose"
    assert worker.cmd == ("docker", "compose", "up", "--wait")
    assert "compose.yaml" in worker.watch
    assert "docker-compose.override.yml" in worker.watch
    assert len(worker.watch) == 8


def test_the_messenger_preset_uses_the_projects_console_script(tmp_path: Path) -> None:
    project = write_project(
        tmp_path, {"shop": "shop:main", "shop-web": "shop.web:main"}, {"src/shop/__init__.py": ""}
    )
    _config(project, "[workers.messenger_consume]\n")

    worker = LocalServerConfig.load(project).workers[0]

    assert worker.cmd == ("uv", "run", "shop", "messenger:consume", "async")
    assert worker.watch == ("src", "config")


def test_the_messenger_preset_needs_one_console_script(tmp_path: Path) -> None:
    project = write_project(tmp_path, {"shop-web": "shop.web:main"}, {})
    _config(project, "[workers.messenger_consume]\n")

    with pytest.raises(InvalidLocalConfigError, match="console script"):
        _ = LocalServerConfig.load(project)


def test_the_messenger_preset_refuses_several_console_scripts(tmp_path: Path) -> None:
    project = write_project(tmp_path, {"shop": "shop:main", "other": "other:main"}, {})
    _config(project, "[workers.messenger_consume]\n")

    with pytest.raises(InvalidLocalConfigError) as caught:
        _ = LocalServerConfig.load(project)

    assert "other" in str(caught.value)
    assert "shop" in str(caught.value)
