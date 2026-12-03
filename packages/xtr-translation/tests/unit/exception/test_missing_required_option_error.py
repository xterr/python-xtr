from __future__ import annotations

from xtr_translation.exception import IncompleteDsnError, MissingRequiredOptionError


def test_it_is_an_incomplete_dsn_error() -> None:
    assert issubclass(MissingRequiredOptionError, IncompleteDsnError)


def test_it_names_the_missing_option() -> None:
    error = MissingRequiredOptionError("project_id")

    assert str(error) == 'The option "project_id" is required but missing.'
    assert error.option == "project_id"


def test_it_names_the_dsn_the_option_is_missing_from() -> None:
    error = MissingRequiredOptionError("project_id", "null://default")

    assert str(error) == (
        'Invalid "null://default" provider DSN: The option "project_id" is required but missing.'
    )
