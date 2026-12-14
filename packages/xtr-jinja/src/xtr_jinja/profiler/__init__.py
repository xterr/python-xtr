"""Recording what each profiled request renders: its templates, their blocks and their macros.

A profiled environment loads its templates as :class:`ProfilingTemplate`, compiles them with
:class:`ProfilingCodeGenerator` and is built with a :class:`ProfilerExtension`; every
rendering then lands in the :class:`ProfileRecorder`'s tree of :class:`Profile` for the
request under way. An environment built without the three compiles and runs no hook.

The recorder keeps each request's tree apart with xtr-http-kernel, so only the bundle
imports this package, and only when that kernel's profiler is on.
"""

from __future__ import annotations

from .profile import Profile, ProfileKind
from .profile_recorder import ProfileRecorder
from .profiler_extension import ProfilerExtension
from .profiling_code_generator import ProfilingCodeGenerator
from .profiling_template import ProfilingTemplate

__all__ = [
    "Profile",
    "ProfileKind",
    "ProfileRecorder",
    "ProfilerExtension",
    "ProfilingCodeGenerator",
    "ProfilingTemplate",
]
