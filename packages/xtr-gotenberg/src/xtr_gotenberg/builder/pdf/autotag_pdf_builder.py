"""The builder tagging untagged PDFs."""

from __future__ import annotations

from typing import final

from xtr_gotenberg.stage import AutotagStage

from ._stage_options import StageOptionsBuilder

__all__ = ["AutotagPdfBuilder"]


@final
class AutotagPdfBuilder(StageOptionsBuilder, stage=AutotagStage):
    """Infers a structure tree for each untagged PDF, so assistive technology can read it.

    Sends to ``forms/pdf/autotag`` the PDFs alone: the operation takes no option.
    """
