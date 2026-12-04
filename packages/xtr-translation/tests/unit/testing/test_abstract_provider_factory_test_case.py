"""The provider-factory suite's shape, which its runs against real factories do not check.

The suite's bodies run in ``tests/unit/provider/test_null_provider_factory.py`` and
``tests/unit/provider/test_abstract_provider_factory.py``.
"""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, cast

import pytest

from xtr_translation.testing import AbstractProviderFactoryTestCase

if TYPE_CHECKING:
    from collections.abc import Callable


def declared_tests() -> frozenset[str]:
    return frozenset(
        name for name in vars(AbstractProviderFactoryTestCase) if name.startswith("test_")
    )


def test_it_declares_exactly_the_expected_tests() -> None:
    assert declared_tests() == {"test_supports", "test_create", "test_unsupported_scheme_error"}


def test_every_test_is_documented() -> None:
    for name in declared_tests():
        member = cast("object", getattr(AbstractProviderFactoryTestCase, name))
        assert inspect.getdoc(member), name


def test_it_is_not_collected_as_a_test_case_itself() -> None:
    assert AbstractProviderFactoryTestCase.__test__ is False


def test_create_factory_asks_the_subclass_for_one() -> None:
    with pytest.raises(NotImplementedError):
        _ = AbstractProviderFactoryTestCase().create_factory()


@pytest.mark.parametrize("cases", ["supports_cases", "create_cases", "unsupported_scheme_cases"])
def test_every_case_list_asks_the_subclass_for_its_cases(cases: str) -> None:
    with pytest.raises(NotImplementedError):
        _ = cast("Callable[[], object]", getattr(AbstractProviderFactoryTestCase, cases))()
