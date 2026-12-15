"""One timed rendering — a template, a block or a macro — and what it rendered on the way."""

from __future__ import annotations

from typing import Final, Literal, final

__all__ = ["UNNAMED_TEMPLATE", "Profile", "ProfileKind"]

type ProfileKind = Literal["root", "template", "block", "macro"]
"""What a profile times: a whole request, or one template, block or macro rendered in it."""

UNNAMED_TEMPLATE: Final = "<template>"
"""The name a template built from a string is recorded under: it was loaded under none."""


@final
class Profile:
    """How long one rendering took, and the renderings it made while it ran.

    A request's profile is a tree. Its root stands for the request; under it comes every
    template the request rendered, and under each of those the blocks, the macros and the
    other templates it ran, each nested where it ran. Every time is in milliseconds.

    A profile is filled in as the rendering goes: its recorder adds what runs under it and
    sets :attr:`ended` when it stops.

    Attributes:
        kind: What is timed.
        template: The template the block or the macro is defined in; the template itself
            when one is timed.
        name: The block's or the macro's name; the template's when one is timed.
        started: When the rendering started, since the epoch.
        ended: When it stopped, since the epoch; ``None`` while it runs.
    """

    __slots__ = ("_children", "ended", "kind", "name", "started", "template")

    def __init__(self, kind: ProfileKind, template: str, name: str, started: float) -> None:
        """Time the ``kind`` named ``name`` of ``template``, running since ``started``."""
        self.kind: ProfileKind = kind
        self.template = template
        self.name = name
        self.started = started
        self.ended: float | None = None
        self._children: list[Profile] = []

    @property
    def children(self) -> tuple[Profile, ...]:
        """What ran while this rendering did, in the order it started."""
        return tuple(self._children)

    @property
    def last_child(self) -> Profile | None:
        """What started last while this rendering ran; ``None`` until anything did.

        Read without copying :attr:`children`, so finding where a rendering nests costs the
        depth of the tree, however many renderings each level holds.
        """
        return self._children[-1] if self._children else None

    def add_child(self, profile: Profile) -> None:
        """Record ``profile`` as having run while this rendering did."""
        self._children.append(profile)

    @property
    def duration(self) -> float:
        """How long the rendering took, what ran under it included; ``0.0`` while it runs.

        A request does more than render, so the root's duration is the time its templates
        took together, not the time from its start to its end.
        """
        if self.kind == "root":
            return sum(child.duration for child in self._children)
        return self.ended - self.started if self.ended is not None else 0.0

    @property
    def self_duration(self) -> float:
        """How long the rendering took without what ran under it.

        Never negative: a rendering abandoned unfinished may be closed only after the one
        it ran under.
        """
        return max(0.0, self.duration - sum(child.duration for child in self._children))

    @property
    def template_count(self) -> int:
        """How many templates rendered under this one, at every depth."""
        return _count(self, "template")

    @property
    def block_count(self) -> int:
        """How many blocks rendered under this one, at every depth."""
        return _count(self, "block")

    @property
    def macro_count(self) -> int:
        """How many macro calls ran under this one, at every depth."""
        return _count(self, "macro")

    def templates(self) -> dict[str, int]:
        """Return how many times each template rendered under this one, first rendered first."""
        counts: dict[str, int] = {}
        for child in self._children:
            if child.kind == "template":
                counts[child.template] = counts.get(child.template, 0) + 1
            for template, count in child.templates().items():
                counts[template] = counts.get(template, 0) + count
        return counts

    def to_data(self) -> dict[str, object]:
        """Return the profile and everything under it as plain data, for a collector to keep."""
        return {
            "kind": self.kind,
            "template": self.template,
            "name": self.name,
            "started": self.started,
            "ended": self.ended,
            "duration": self.duration,
            "self_duration": self.self_duration,
            "children": [child.to_data() for child in self._children],
        }


def _count(profile: Profile, kind: ProfileKind) -> int:
    """Return how many renderings of ``kind`` ran under ``profile``, at every depth."""
    return sum(int(child.kind == kind) + _count(child, kind) for child in profile.children)
