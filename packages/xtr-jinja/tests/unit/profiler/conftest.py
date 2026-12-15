"""A recorder on a frozen clock, and the environments it profiles."""

from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_clock import MockClock

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.profiler import (
    ProfileRecorder,
    ProfilerExtension,
    ProfilingCodeGenerator,
    ProfilingTemplate,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_jinja.profiler import Profile


@pytest.fixture
def clock() -> MockClock:
    return MockClock("2026-01-01 00:00:00")


@pytest.fixture
def recorder(clock: MockClock) -> ProfileRecorder:
    return ProfileRecorder(clock)


@pytest.fixture
def profiled(
    recorder: ProfileRecorder, clock: MockClock
) -> Callable[[Mapping[str, str]], jinja2.Environment]:
    """Build an environment ``recorder`` profiles, whose templates pass time with ``tick(ms)``."""

    def tick(milliseconds: int) -> str:
        clock.sleep(milliseconds / 1000)
        return ""

    def build(templates: Mapping[str, str]) -> jinja2.Environment:
        return create_environment(
            EnvironmentOptions(),
            jinja2.DictLoader(dict(templates)),
            [ProfilerExtension(recorder)],
            {"tick": tick},
            code_generator_class=ProfilingCodeGenerator,
            template_class=ProfilingTemplate,
        )

    return build


@pytest.fixture
def outline() -> Callable[[Profile], list[str]]:
    """Describe what a profile recorded: one line for each rendering, indented under its parent."""
    return _outline


def _outline(profile: Profile) -> list[str]:
    return [line for child in profile.children for line in _lines(child, 0)]


def _lines(profile: Profile, depth: int) -> list[str]:
    rendered = profile.name if profile.kind == "template" else f"{profile.template}::{profile.name}"
    own = f"{'  ' * depth}{profile.kind} {rendered}"
    return [own, *(line for child in profile.children for line in _lines(child, depth + 1))]
