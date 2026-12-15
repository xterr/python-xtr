"""Recording what a profiled request renders, as a tree of timed renderings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_clock import MonotonicClock
from xtr_http_kernel.data_collector import RequestTrace

from .profile import Profile

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_stopwatch import Stopwatch, StopwatchEvent

    from .profile import ProfileKind

__all__ = ["ProfileRecorder"]

_ROOT_NAME: Final = "main"
_STOPWATCH_CATEGORY: Final = "template"
_MILLISECONDS_PER_SECOND: Final = 1000.0


@final
class ProfileRecorder:
    """Times every template, block and macro a profiled request renders.

    The hooks of a profiled environment :meth:`enter` a rendering as it starts and
    :meth:`leave` it as it stops; in between, whatever else starts is recorded under it. The
    tree belongs to the request being profiled — :meth:`begin` starts it, in the request's
    own context — so two requests rendering at once each record their own, and outside a
    profiled request nothing is kept.

    A request renders one thing at a time, so where a rendering nests is read from the tree
    itself: under the innermost rendering still running. Leaving therefore needs nothing
    but the profile, and still works for a stream abandoned unfinished, which is closed
    later and from another context. A request that does render in several tasks at once
    still records every rendering and how long it took, but one task's may then nest under
    another's.
    """

    __slots__ = ("_clock", "_events", "_stopwatch", "_trace")

    def __init__(
        self, clock: ClockInterface | None = None, stopwatch: Stopwatch | None = None
    ) -> None:
        """Make a recorder reading ``clock``.

        Args:
            clock: What time is read from. ``None`` uses a
                :class:`~xtr_clock.MonotonicClock`, because a duration must not follow a
                wall-clock correction.
            stopwatch: Where each template is also timed, as an event of the category
                ``template`` named after it, so it shows on the request's timeline.
        """
        self._clock: ClockInterface = clock if clock is not None else MonotonicClock()
        self._stopwatch = stopwatch
        self._trace: RequestTrace[Profile] = RequestTrace("jinja_profile")
        self._events: dict[Profile, StopwatchEvent] = {}

    def begin(self) -> Profile:
        """Start recording the calling context's request, and return its empty root."""
        self._trace.begin()
        root = Profile("root", _ROOT_NAME, _ROOT_NAME, self._now())
        self._trace.record(root)
        return root

    def root(self) -> Profile | None:
        """Return the root of the request being recorded; ``None`` outside a profiled one."""
        recorded = self._trace.entries()
        return recorded[0] if recorded else None

    def enter(self, kind: ProfileKind, template: str, name: str) -> Profile | None:
        """Start timing a rendering, under the innermost one still running.

        Args:
            kind: What is rendered.
            template: The template a block or a macro is defined in, or the one rendered.
            name: The block's or the macro's name, or the template's.

        Returns:
            The profile to :meth:`leave` when the rendering stops; ``None`` outside a
            profiled request, where nothing is recorded.
        """
        root = self.root()
        if root is None:
            return None
        profile = Profile(kind, template, name, self._now())
        _innermost_running(root).add_child(profile)
        # Timed only where the request opened a section, as everything timing itself on a
        # shared stopwatch is: a context nobody reads must not accumulate events.
        if (
            kind == "template"
            and self._stopwatch is not None
            and self._stopwatch.has_open_section()
        ):
            self._events[profile] = self._stopwatch.start(name, _STOPWATCH_CATEGORY)
        return profile

    def leave(self, profile: Profile | None) -> None:
        """Stop timing ``profile``; ``None``, entered outside a profiled request, is ignored."""
        if profile is None:
            return
        profile.ended = self._now()
        # The event itself, not its name: the stopwatch may be in another section by now.
        event = self._events.pop(profile, None)
        if event is not None:
            _ = event.stop()

    def _now(self) -> float:
        return self._clock.now().timestamp() * _MILLISECONDS_PER_SECOND


def _innermost_running(root: Profile) -> Profile:
    """Return the deepest profile under ``root`` still running, or ``root`` when none is.

    Only the last rendering of a level is followed down, so the walk costs the depth of the
    tree: a request calling a macro thousands of times does not copy every call made so far
    at each one.
    """
    innermost = root
    last = root.last_child
    while last is not None and last.ended is None:
        innermost = last
        last = innermost.last_child
    return innermost
