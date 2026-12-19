from __future__ import annotations

from xtr_asset.data_collector import AssetLookup


def test_it_is_kept_as_plain_data() -> None:
    lookup = AssetLookup("url", "src/main.ts", "app", "/build/assets/main-A1.js")

    assert lookup.to_data() == {
        "method": "url",
        "path": "src/main.ts",
        "package": "app",
        "answer": "/build/assets/main-A1.js",
    }
