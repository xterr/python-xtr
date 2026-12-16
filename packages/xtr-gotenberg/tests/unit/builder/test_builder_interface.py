from __future__ import annotations

from tests.support.sample_builder import sample_builder
from xtr_gotenberg.builder import BodyBag, BuilderInterface, HeadersBag


class _Collector:
    """A builder written without the interface, which still satisfies it by shape."""

    def get_body_bag(self) -> BodyBag:
        return BodyBag()

    def get_headers_bag(self) -> HeadersBag:
        return HeadersBag()


def test_a_structural_match_satisfies_the_interface() -> None:
    assert isinstance(_Collector(), BuilderInterface)


def test_a_class_without_the_bags_does_not_satisfy_the_interface() -> None:
    class _WithoutBags:
        pass

    assert not isinstance(_WithoutBags(), BuilderInterface)


def test_a_builder_made_from_the_abstract_one_satisfies_the_interface() -> None:
    assert isinstance(sample_builder(), BuilderInterface)
