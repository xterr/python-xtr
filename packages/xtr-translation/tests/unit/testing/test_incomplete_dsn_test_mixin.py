"""The incomplete-DSN suite's shape.

Its body runs in ``tests/unit/provider/test_abstract_provider_factory.py``.
"""

from __future__ import annotations

import inspect
from typing import cast

import pytest

from xtr_translation.testing import IncompleteDsnTestMixin


def test_it_declares_exactly_the_expected_tests() -> None:
    declared = {name for name in vars(IncompleteDsnTestMixin) if name.startswith("test_")}

    assert declared == {"test_incomplete_dsn_error"}
    assert inspect.getdoc(cast("object", IncompleteDsnTestMixin.test_incomplete_dsn_error))


def test_it_asks_the_subclass_for_a_factory_and_its_cases() -> None:
    with pytest.raises(NotImplementedError):
        _ = IncompleteDsnTestMixin().create_factory()
    with pytest.raises(NotImplementedError):
        _ = IncompleteDsnTestMixin.incomplete_dsn_cases()
