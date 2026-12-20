from __future__ import annotations

from xtr_asset.entry import RenderedTags


def test_nothing_is_rendered_at_first() -> None:
    assert "/build/assets/main-A1.js" not in RenderedTags()


def test_a_url_once_added_is_rendered() -> None:
    rendered = RenderedTags()

    rendered.add("/build/assets/main-A1.js")

    assert "/build/assets/main-A1.js" in rendered


def test_each_response_keeps_its_own_urls() -> None:
    first, second = RenderedTags(), RenderedTags()

    first.add("/build/assets/main-A1.js")

    assert "/build/assets/main-A1.js" not in second
