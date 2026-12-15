"""The behaviours several builders share, each a mixin over :class:`BuilderInterface`.

A builder of a route mixes in those its route reads: :class:`FilesBehavior` for the files to
work on, :class:`ArchivesBehavior` for ZIP archives Gotenberg unpacks,
:class:`DownloadFromBehavior` for files Gotenberg downloads itself, :class:`StagesBehavior`
for the operations run on the result, and :class:`WebhookBehavior` for a file delivered
later. Each writes its fields to the builder's bags under the names Gotenberg reads.
"""

from __future__ import annotations

from .archives_behavior import ArchivesBehavior
from .download_from_behavior import DownloadFromBehavior
from .files_behavior import FilesBehavior
from .stages_behavior import StagesBehavior
from .webhook_behavior import WebhookBehavior

__all__ = [
    "ArchivesBehavior",
    "DownloadFromBehavior",
    "FilesBehavior",
    "StagesBehavior",
    "WebhookBehavior",
]
