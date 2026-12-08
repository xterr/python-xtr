"""What remembers which providers of a pending sign-in were prepared."""

from __future__ import annotations

from xtr_security_core.authentication.token.storage.token_storage import TokenStorage

from xtr_security_two_factor.provider.preparation_recorder_interface import (
    PreparationRecorderInterface,
)
from xtr_security_two_factor.provider.token_preparation_recorder import TokenPreparationRecorder


def test_the_shipped_recorder_answers_to_it() -> None:
    assert isinstance(TokenPreparationRecorder(TokenStorage()), PreparationRecorderInterface)


def test_an_object_that_records_nothing_does_not() -> None:
    assert not isinstance(object(), PreparationRecorderInterface)
