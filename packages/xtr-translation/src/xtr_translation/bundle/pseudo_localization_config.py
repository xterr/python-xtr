"""How the translator disguises its translations, to show where a layout breaks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_translation.exception import InvalidArgumentError

__all__ = ["PseudoLocalizationConfig"]


@final
@dataclass(frozen=True, slots=True)
class PseudoLocalizationConfig:
    """Pseudo-localization: every translation disguised as a longer, accented one.

    Attributes:
        enabled: Whether translations are disguised at all; off by default, and meant for
            development only.
        accents: Replace letters by accented look-alikes.
        expansion_factor: How much longer a translation gets, padded; at least 1.
        brackets: Wrap each translation in brackets, so a cut-off one shows.
        parse_html: Disguise only the text of a translation holding HTML, keeping its tags.
        localizable_html_attributes: The HTML attributes disguised too, such as ``title``.

    Raises:
        InvalidArgumentError: When ``expansion_factor`` is below 1.
    """

    enabled: bool = False
    accents: bool = True
    expansion_factor: float = 1.0
    brackets: bool = True
    parse_html: bool = False
    localizable_html_attributes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a translation shrunk rather than expanded."""
        if self.expansion_factor < 1:
            message = (
                f"pseudo_localization.expansion_factor must be at least 1, not "
                f"{self.expansion_factor}"
            )
            raise InvalidArgumentError(message)
