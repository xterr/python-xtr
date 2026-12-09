"""The recording logger keeps every record it is handed, in order."""

from __future__ import annotations

from xtr_logging_contracts import Level

from tests.support.recording_logger import RecordingLogger


def test_it_keeps_each_record_with_its_level_and_context() -> None:
    logger = RecordingLogger()

    logger.warning("first", {"a": 1})
    logger.info("second")

    assert logger.records == [(Level.WARNING, "first", {"a": 1}), (Level.INFO, "second", {})]
