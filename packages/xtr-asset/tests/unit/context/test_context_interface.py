from __future__ import annotations

import pytest

from xtr_asset import ContextInterface, NullContext, RequestContext


@pytest.mark.parametrize(
    "context",
    [NullContext("", secure=False), RequestContext(NullContext("", secure=False))],
    ids=["null", "request"],
)
def test_every_context_is_recognised_as_a_context(context: object) -> None:
    assert isinstance(context, ContextInterface)


def test_an_object_that_cannot_say_where_it_is_served_is_not_a_context() -> None:
    assert not isinstance(object(), ContextInterface)
