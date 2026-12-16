from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_logging_contracts import AbstractLogger, Level

from xtr_gotenberg.exception import VersionCompatibilityError
from xtr_gotenberg.value_object.version import Version
from xtr_gotenberg.version import version_policy

if TYPE_CHECKING:
    from xtr_logging_contracts import Context, LevelLike


@final
class _RecordingLogger(AbstractLogger):
    """Keeps every record, so a test reads what was logged and at which level."""

    def __init__(self) -> None:
        self.records: list[tuple[Level, Context | None]] = []

    @override
    def log(self, level: LevelLike, message: str, /, context: Context | None = None) -> None:
        self.records.append((Level.parse(level), context))


def test_the_minimum_is_gotenberg_9() -> None:
    assert Version.parse("9.0.0") == version_policy.MINIMUM


def test_the_pinned_release_is_gotenberg_9_14_0() -> None:
    assert Version.parse("9.14.0") == version_policy.PINNED


def test_a_version_below_the_minimum_is_refused_naming_it() -> None:
    with pytest.raises(VersionCompatibilityError, match=r"8\.40\.0"):
        version_policy.check(Version.parse("8.40.0"), None)


def test_a_refused_version_is_not_logged_too() -> None:
    logger = _RecordingLogger()

    with pytest.raises(VersionCompatibilityError):
        version_policy.check(Version.parse("8.40.0"), logger)

    assert logger.records == []


def test_a_version_below_the_pinned_release_is_logged_as_a_warning() -> None:
    logger = _RecordingLogger()

    version_policy.check(Version.parse("9.13.0"), logger)

    assert logger.records == [(Level.WARNING, {"version": "9.13.0", "pinned": "9.14.0"})]


def test_the_minimum_itself_is_accepted_with_a_warning() -> None:
    logger = _RecordingLogger()

    version_policy.check(Version.parse("9.0.0"), logger)

    assert [level for level, _ in logger.records] == [Level.WARNING]


def test_a_version_below_the_pinned_release_is_accepted_without_a_logger() -> None:
    version_policy.check(Version.parse("9.13.0"), None)


def test_the_pinned_release_logs_nothing() -> None:
    logger = _RecordingLogger()

    version_policy.check(Version.parse("9.14.0"), logger)

    assert logger.records == []


def test_a_newer_release_logs_nothing() -> None:
    logger = _RecordingLogger()

    version_policy.check(Version.parse("10.0.0"), logger)

    assert logger.records == []
