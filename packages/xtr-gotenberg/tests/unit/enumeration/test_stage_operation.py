from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import StageOperation


@pytest.mark.parametrize("operation", list(StageOperation))
def test_an_operation_is_sent_as_the_op_key_gotenberg_reads(operation: StageOperation) -> None:
    assert f"{operation}" == operation.value


def test_an_operation_is_read_back_from_its_route_name() -> None:
    assert StageOperation("extract-attachments") is StageOperation.EXTRACT_ATTACHMENTS
