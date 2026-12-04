"""The catalogue operation contract is checkable at runtime by shape alone."""

from __future__ import annotations

from xtr_translation.catalogue import OperationInterface
from xtr_translation.message_catalogue import MessageCatalogue


class _Conforming:
    def get_domains(self) -> list[str]:
        return []

    def get_messages(self, domain: str) -> dict[str, str]:
        del domain
        return {}

    def get_new_messages(self, domain: str) -> dict[str, str]:
        del domain
        return {}

    def get_obsolete_messages(self, domain: str) -> dict[str, str]:
        del domain
        return {}

    def get_result(self) -> MessageCatalogue:
        return MessageCatalogue("en")


def test_a_class_with_the_five_methods_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), OperationInterface)


def test_an_object_without_them_does_not() -> None:
    assert not isinstance(object(), OperationInterface)
