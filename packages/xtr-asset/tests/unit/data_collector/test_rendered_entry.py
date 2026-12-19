from __future__ import annotations

from xtr_asset.data_collector import RenderedEntry

CLIENT = '<script type="module" src="http://127.0.0.1:5173/build/@vite/client"></script>'


def test_it_is_kept_as_plain_data() -> None:
    entry = RenderedEntry("script", "src/main.ts", None, (CLIENT,), "http://127.0.0.1:5173")

    assert entry.to_data() == {
        "kind": "script",
        "entry": "src/main.ts",
        "package": None,
        "tags": [CLIENT],
        "dev_server": "http://127.0.0.1:5173",
    }
