from __future__ import annotations

import pytest

from tests.support.environment import environment
from xtr_web_profiler.templating import dump, format_bytes, format_ms, format_time


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "n/a"),
        (512, "512 B"),
        (1536, "1.5 KiB"),
        (3 * 1024**3, "3.0 GiB"),
        (2 * 1024**5, "2048.0 TiB"),
    ],
)
def test_sizes_are_shown_in_the_largest_unit_they_fill(value: int | None, expected: str) -> None:
    assert format_bytes(value) == expected


def test_durations_and_times_are_shown_readably() -> None:
    assert format_ms(12.345) == "12.3 ms"
    assert format_ms(None) == "n/a"
    assert format_time(1_767_225_600) == "2026-01-01 00:00:00"
    assert format_time(None) == "n/a"


@pytest.mark.anyio
async def test_a_file_link_follows_the_configured_format() -> None:
    source = "{{ file | file_link(3) }}"

    linked = (
        await environment("vscode://file/{file}:{line}")
        .from_string(source)
        .render_async(file="a.py")
    )
    unlinked = await environment().from_string(source).render_async(file="a.py")

    assert (linked, unlinked) == ("vscode://file/a.py:3", "None")


@pytest.mark.anyio
async def test_the_sizes_durations_and_times_are_filters_of_the_environment() -> None:
    source = "{{ size | format_bytes }}|{{ took | format_ms }}|{{ at | format_time }}"

    rendered = (
        await environment()
        .from_string(source)
        .render_async(size=1536, took=12.345, at=1_767_225_600)
    )

    assert rendered == "1.5 KiB|12.3 ms|2026-01-01 00:00:00"


@pytest.mark.anyio
async def test_a_kept_value_is_dumped_by_the_filter_and_by_the_function_alike() -> None:
    kept = {"kind": "str", "type": "str", "value": "<b>"}

    rendered = (
        await environment()
        .from_string("{{ kept | profiler_dump }}|{{ dump(kept) }}")
        .render_async(kept=kept)
    )

    assert rendered == f"{dump(kept)}|{dump(kept)}"
