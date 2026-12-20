from __future__ import annotations

import pytest

from xtr_asset import AllowList


def test_a_path_matching_a_pattern_is_allowed() -> None:
    assert AllowList(("robots.txt", "icons/*.svg")).allows("icons/logo.svg") is True


def test_a_path_matching_no_pattern_is_refused() -> None:
    assert AllowList(("icons/*.svg",)).allows("icons/logo.png") is False


def test_with_no_pattern_nothing_is_allowed() -> None:
    assert AllowList(()).allows("robots.txt") is False


def test_a_pattern_matches_with_the_case_it_is_written_in() -> None:
    assert AllowList(("*.svg",)).allows("LOGO.SVG") is False


def test_a_path_is_matched_once_normalised() -> None:
    assert AllowList(("icons/logo.svg",)).allows("./icons//logo.svg") is True


@pytest.mark.parametrize(
    "path",
    [
        "../pyproject.toml",
        "icons/../../pyproject.toml",
        "icons/..",
        "/etc/passwd",
        "icons\\logo.svg",
        "icons/logo.svg\x00.png",
        "C:/Windows/win.ini",
        "c:win.ini",
        "",
    ],
)
def test_a_path_that_could_leave_the_directory_is_refused_whatever_the_patterns(
    path: str,
) -> None:
    assert AllowList(("*",)).allows(path) is False
