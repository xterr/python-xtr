"""What every catalogue operation shares, run against each of them."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, cast

import pytest

from tests.support.catalogue_state import catalogue_state
from tests.support.catalogue_without_metadata import CatalogueWithoutMetadata
from xtr_translation.catalogue import (
    AbstractOperation,
    MergeOperation,
    OperationInterface,
    TargetOperation,
)
from xtr_translation.catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from xtr_translation.exception import InvalidArgumentError, LogicError
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.message_catalogue_interface import MessageCatalogueInterface
from xtr_translation.metadata_aware_interface import MetadataAwareInterface

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_translation.catalogue.abstract_operation import Batch

_EACH_OPERATION = pytest.mark.parametrize(
    "operation_class", [MergeOperation, TargetOperation], ids=["merge", "target"]
)
# Declared as object so the checker does not narrow it to a literal the cast below would refuse.
_UNKNOWN_BATCH: object = "other"


@_EACH_OPERATION
def test_it_satisfies_the_operation_contract(operation_class: type[AbstractOperation]) -> None:
    operation = operation_class(MessageCatalogue("en"), MessageCatalogue("en"))

    assert isinstance(operation, OperationInterface)


@_EACH_OPERATION
def test_two_empty_catalogues_have_no_domains(operation_class: type[AbstractOperation]) -> None:
    operation = operation_class(MessageCatalogue("en"), MessageCatalogue("en"))

    assert operation.get_domains() == []


@_EACH_OPERATION
def test_the_domains_are_those_of_both_catalogues_each_once(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(
        MessageCatalogue("en", {"a": {}, "b": {}}), MessageCatalogue("en", {"b": {}, "c": {}})
    )

    assert operation.get_domains() == ["a", "b", "c"]


@_EACH_OPERATION
def test_an_icu_bucket_holding_messages_is_a_domain_of_its_own(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "{n}"}}),
        MessageCatalogue("en", {"other+intl-icu": {}}),
    )

    assert operation.get_domains() == ["messages", "messages+intl-icu", "other"]


@_EACH_OPERATION
@pytest.mark.parametrize(
    "reader",
    [
        AbstractOperation.get_messages,
        AbstractOperation.get_new_messages,
        AbstractOperation.get_obsolete_messages,
    ],
    ids=["all", "new", "obsolete"],
)
def test_the_messages_of_an_unknown_domain_are_refused(
    operation_class: type[AbstractOperation],
    reader: Callable[[AbstractOperation, str], dict[str, str]],
) -> None:
    operation = operation_class(MessageCatalogue("en"), MessageCatalogue("en"))

    with pytest.raises(InvalidArgumentError, match=re.escape('Invalid domain: "domain".')):
        _ = reader(operation, "domain")


@_EACH_OPERATION
def test_an_empty_domain_has_no_messages(operation_class: type[AbstractOperation]) -> None:
    operation = operation_class(MessageCatalogue("en", {"a": {}}), MessageCatalogue("en"))

    assert operation.get_messages("a") == {}


@_EACH_OPERATION
def test_two_empty_catalogues_give_an_empty_result(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(MessageCatalogue("en"), MessageCatalogue("en"))

    assert catalogue_state(operation.get_result()) == catalogue_state(MessageCatalogue("en"))


@_EACH_OPERATION
def test_catalogues_of_different_locales_are_refused(
    operation_class: type[AbstractOperation],
) -> None:
    with pytest.raises(
        LogicError, match=re.escape("Operated catalogues must belong to the same locale.")
    ):
        _ = operation_class(MessageCatalogue("en"), MessageCatalogue("fr"))


@_EACH_OPERATION
def test_moving_messages_to_icu_domains_keeps_the_catalogue_metadata(
    operation_class: type[AbstractOperation],
) -> None:
    target = MessageCatalogue("en", {"messages": {"foo": "bar"}})
    target.set_catalogue_metadata("foo", "bar")
    operation = operation_class(MessageCatalogue("en"), target)

    operation.move_messages_to_intl_domains_if_possible()

    assert operation.get_result().get_catalogue_metadata(domain="messages+intl-icu") == {
        "foo": "bar"
    }


@_EACH_OPERATION
def test_moving_the_new_messages_puts_them_in_the_icu_bucket(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(
        MessageCatalogue("en"), MessageCatalogue("en", {"messages": {"a": "new_a"}})
    )

    operation.move_messages_to_intl_domains_if_possible(AbstractOperation.NEW_BATCH)

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"a": "new_a"}})
    )


@_EACH_OPERATION
def test_moving_keeps_what_the_icu_bucket_already_says_about_itself(
    operation_class: type[AbstractOperation],
) -> None:
    target = MessageCatalogue("en", {"messages": {"foo": "bar"}})
    target.set_catalogue_metadata("format", "plain")
    target.set_catalogue_metadata("format", "icu", "messages+intl-icu")
    operation = operation_class(MessageCatalogue("en"), target)

    operation.move_messages_to_intl_domains_if_possible()

    assert operation.get_result().get_catalogue_metadata("format", "messages+intl-icu") == "icu"


@_EACH_OPERATION
def test_catalogues_holding_no_metadata_give_a_result_without_any(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(
        CatalogueWithoutMetadata("en", {"messages": {"a": "old_a"}}),
        CatalogueWithoutMetadata("en", {"messages+intl-icu": {"a": "new_a", "b": "new_b"}}),
    )

    assert catalogue_state(operation.get_result()) == catalogue_state(
        MessageCatalogue("en", {"messages+intl-icu": {"b": "new_b", "a": "new_a"}})
    )


def test_the_catalogue_without_metadata_answers_no_metadata_contract() -> None:
    catalogue = CatalogueWithoutMetadata("en", {"messages": {"a": "a"}})

    assert isinstance(catalogue, MessageCatalogueInterface)
    assert not isinstance(catalogue, MetadataAwareInterface)
    assert not isinstance(catalogue, CatalogueMetadataAwareInterface)


@_EACH_OPERATION
def test_messages_stay_plain_when_the_source_has_only_plain_ones(
    operation_class: type[AbstractOperation],
) -> None:
    operation = operation_class(
        MessageCatalogue("en", {"messages": {"a": "old_a"}}),
        MessageCatalogue("en", {"messages": {"a": "new_a", "b": "new_b"}}),
    )

    operation.move_messages_to_intl_domains_if_possible()

    assert operation.get_result().all("messages+intl-icu") == {}


@_EACH_OPERATION
def test_an_unknown_batch_is_refused(operation_class: type[AbstractOperation]) -> None:
    operation = operation_class(
        MessageCatalogue("en"), MessageCatalogue("en", {"messages": {"a": "a"}})
    )

    with pytest.raises(InvalidArgumentError, match='must be one of "all", "new", "obsolete"'):
        operation.move_messages_to_intl_domains_if_possible(cast("Batch", _UNKNOWN_BATCH))
