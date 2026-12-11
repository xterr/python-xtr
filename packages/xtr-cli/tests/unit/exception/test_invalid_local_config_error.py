from __future__ import annotations

from xtr_cli.exception import CliError, InvalidLocalConfigError


def test_the_error_names_the_file_and_the_reason() -> None:
    error = InvalidLocalConfigError("/shop/.xtr.local.toml", "unknown key 'bogus' in [http]")

    assert str(error) == "/shop/.xtr.local.toml: unknown key 'bogus' in [http]"
    assert error.file == "/shop/.xtr.local.toml"
    assert error.reason == "unknown key 'bogus' in [http]"
    assert isinstance(error, CliError)
