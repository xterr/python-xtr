"""Every template, block and macro the profiled request rendered, and how long each took."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_jinja.profiler import ProfileRecorder  # noqa: TC001 — read at runtime by the container

if TYPE_CHECKING:
    from xtr_http_kernel.data_collector import ProfiledRequest

    from xtr_jinja.profiler import Profile

__all__ = ["JinjaDataCollector"]

_NAME: Final = "jinja"


@final
class JinjaDataCollector:
    """Keeps the tree of what the profiled request rendered, and the totals its panel shows.

    A profiled environment records each template, block and macro a request renders into the
    recorder, under the request's own root — :meth:`begin_request` starts it as a profiled
    request arrives — so two requests served at once each keep their own, and a request that
    is not profiled keeps nothing. The tree is read as the response starts, and again once it
    has left, so what a streamed body rendered is there too.

    The render time is the time the templates the request rendered took, added up: the time
    the request spent elsewhere — its endpoint, its database — is left out.
    """

    __slots__ = ("_recorder",)

    def __init__(self, recorder: ProfileRecorder) -> None:
        """Read what ``recorder`` records for the request being profiled."""
        self._recorder = recorder

    @property
    def name(self) -> str:
        """``"jinja"``."""
        return _NAME

    def begin_request(self) -> None:
        """Start recording the profiled request that just arrived."""
        _ = self._recorder.begin()

    def collect(self, profiled: ProfiledRequest) -> dict[str, object]:
        """Return what rendered so far; what renders as the body streams follows later."""
        del profiled
        return _summary(self._closed_root())

    def late_collect(self, data: dict[str, object], profiled: ProfiledRequest) -> dict[str, object]:
        """Return everything the request rendered, the body included.

        Read where the request's recording can no longer be reached, what was collected with
        the response stands.
        """
        del profiled
        root = self._closed_root()
        return _summary(root) if root is not None else data

    def _closed_root(self) -> Profile | None:
        """Return the request's root, closed as of now; ``None`` outside a profiled request."""
        root = self._recorder.root()
        self._recorder.leave(root)
        return root


def _summary(root: Profile | None) -> dict[str, object]:
    """Return ``root``'s tree and its totals, as plain data; nothing rendered without one."""
    if root is None:
        return {
            "profile": None,
            "duration_ms": 0.0,
            "template_count": 0,
            "block_count": 0,
            "macro_count": 0,
            "templates": {},
        }
    return {
        "profile": root.to_data(),
        "duration_ms": root.duration,
        "template_count": root.template_count,
        "block_count": root.block_count,
        "macro_count": root.macro_count,
        "templates": root.templates(),
    }
