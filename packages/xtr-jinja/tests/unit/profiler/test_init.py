from __future__ import annotations

from xtr_jinja import profiler


def test_every_exported_name_resolves() -> None:
    assert [name for name in profiler.__all__ if not hasattr(profiler, name)] == []


def test_it_exports_the_profile_its_recorder_and_the_profiling_classes() -> None:
    assert sorted(profiler.__all__) == [
        "Profile",
        "ProfileKind",
        "ProfileRecorder",
        "ProfilerExtension",
        "ProfilingCodeGenerator",
        "ProfilingTemplate",
    ]
