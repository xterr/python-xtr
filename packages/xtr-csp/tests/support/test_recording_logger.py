"""The recording logger keeps every call, in order, with its level and context."""

from __future__ import annotations

from xtr_logging_contracts import Level, LoggerInterface

from tests.support.recording_logger import RecordingLogger


def test_it_is_a_logger() -> None:
    assert isinstance(RecordingLogger(), LoggerInterface)


def test_it_records_each_call_with_its_level_message_and_context() -> None:
    logger = RecordingLogger()

    logger.log("warning", "w {key}", {"key": "a"})
    logger.notice("n")

    assert logger.records == [
        (Level.WARNING, "w {key}", {"key": "a"}),
        (Level.NOTICE, "n", {}),
    ]
