"""The builder filling the form fields of each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.stage import SetFormStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["SetFormPdfBuilder"]


@final
class SetFormPdfBuilder(StageOptionsBuilder, stage=SetFormStage):
    """Fills form fields of each PDF, keyed by their fully qualified names.

    Sends to ``forms/pdf/set-form``, the options of :class:`~xtr_gotenberg.stage.SetFormStage`.
    """

    def fields(self, fields: Mapping[str, str | tuple[str, ...]]) -> Self:
        """Give the value of each field to fill, in place of any fields given before.

        The fields are taken as they are when given: a mapping changed afterwards changes
        nothing sent.

        Args:
            fields: Each field's fully qualified name mapped to its value: text, a check
                box's state such as ``"Yes"`` or ``"Off"``, or the choices of a list that
                selects several. None at all unsets them.

        Returns:
            This builder.
        """
        return self._set_stage_option("fields", dict(fields) or None)
