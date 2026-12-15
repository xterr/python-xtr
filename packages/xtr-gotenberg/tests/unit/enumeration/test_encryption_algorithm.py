from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import EncryptionAlgorithm


@pytest.mark.parametrize("algorithm", list(EncryptionAlgorithm))
def test_an_algorithm_is_sent_as_the_value_gotenberg_reads(
    algorithm: EncryptionAlgorithm,
) -> None:
    assert f"{algorithm}" == algorithm.value


def test_an_algorithm_is_read_back_from_its_value() -> None:
    assert EncryptionAlgorithm("rc4-128") is EncryptionAlgorithm.RC4_128
