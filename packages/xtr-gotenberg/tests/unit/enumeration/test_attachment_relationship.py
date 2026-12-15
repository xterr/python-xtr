from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import AttachmentRelationship


@pytest.mark.parametrize("relationship", list(AttachmentRelationship))
def test_a_relationship_is_sent_as_the_value_gotenberg_reads(
    relationship: AttachmentRelationship,
) -> None:
    assert f"{relationship}" == relationship.value


def test_a_relationship_is_read_back_from_its_value() -> None:
    assert AttachmentRelationship("Supplement") is AttachmentRelationship.SUPPLEMENT
