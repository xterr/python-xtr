from __future__ import annotations

import base64
import re

from xtr_csp import NonceGenerator


def test_a_nonce_is_url_safe_base64_without_padding() -> None:
    assert re.fullmatch(r"[A-Za-z0-9_-]{22}", NonceGenerator().generate())


def test_a_nonce_carries_128_random_bits() -> None:
    nonce = NonceGenerator().generate()

    assert len(base64.urlsafe_b64decode(nonce + "==")) == 16


def test_every_nonce_is_fresh() -> None:
    generator = NonceGenerator()

    assert generator.generate() != generator.generate()
