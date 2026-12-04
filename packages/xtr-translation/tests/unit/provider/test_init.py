from __future__ import annotations

import xtr_translation.provider


def test_every_exported_name_exists() -> None:
    for name in xtr_translation.provider.__all__:
        assert hasattr(xtr_translation.provider, name), name
