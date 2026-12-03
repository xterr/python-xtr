"""A ready-made body for the translator and locale-aware contracts."""

from __future__ import annotations

import re
from decimal import Decimal
from math import inf, isfinite
from typing import TYPE_CHECKING

from .exception.invalid_argument_error import InvalidArgumentError
from .replace_parameters import replace_parameters
from .translatable_interface import TranslatableInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["TranslatorMixin"]

_ONLY_PIPES = re.compile(r"\|+")

# One form per match: a doubled pipe is an escaped literal, so it stays inside its form
# rather than splitting it. Possessive, so a long message is scanned once, never re-walked.
_FORMS = re.compile(r"(?:\|\||[^|])++")

# An interval ahead of a form's text: a finite set of counts in braces, or two bounds whose
# brackets say whether each end is included.
_INTERVAL = re.compile(
    r"""^(?P<interval>
        (?P<set>\{\s*
            (?P<set_numbers>-?\d+(\.\d+)?[\s*,\s*\-?\d+(\.\d+)?]*)
        \s*\})

            |

        (?P<left_delimiter>[\[\]])
            \s*
            (?P<left>-Inf|-?\d+(\.\d+)?)
            \s*,\s*
            (?P<right>\+?Inf|-?\d+(\.\d+)?)
            \s*
        (?P<right_delimiter>[\[\]])
    )\s*(?P<message>.*?)$""",
    re.VERBOSE | re.DOTALL,
)

# A label ahead of a form's text, there for the translator's eyes only. ASCII, so what counts
# as a label does not change with the message's language.
_LABEL = re.compile(r"\w+:\s*(?P<message>.*?)$", re.ASCII)


def _as_number(value: object) -> float | None:
    """``value`` read as a count, or ``None`` when it is not one.

    A count may arrive as an int, a float, a :class:`~decimal.Decimal` or a numeric string.
    A bool is not a count, int though it is: ``True`` in a message should read ``True``.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _forms_of(message_id: str) -> list[str]:
    """The message's plural forms, in the order they are written.

    A message of nothing but pipes is a catalogue's untranslated plural entry: every form is
    empty, and the pipes themselves say how many there are.
    """
    if _ONLY_PIPES.fullmatch(message_id):
        return message_id.split("|")
    return _FORMS.findall(message_id)


def _interval_selects(matched: re.Match[str], number: float) -> str | None:
    """The matched interval's text when ``number`` falls inside it, else ``None``."""
    if matched.group("set") is not None:
        for candidate in matched.group("set_numbers").split(","):
            try:
                value = float(candidate)
            except ValueError:
                continue
            if number == value:
                return matched.group("message")
        return None
    left_text = matched.group("left")
    right_text = matched.group("right")
    left_bound = -inf if left_text == "-Inf" else float(left_text)
    right_bound = inf if right_text.endswith("Inf") else float(right_text)
    above_left = (
        number >= left_bound if matched.group("left_delimiter") == "[" else number > left_bound
    )
    below_right = (
        number <= right_bound if matched.group("right_delimiter") == "]" else number < right_bound
    )
    if above_left and below_right:
        return matched.group("message")
    return None


class TranslatorMixin:
    """Everything of the translator and locale-aware contracts a catalogue does not own.

    Derive from it and the pipe and interval plural syntax, parameter replacement and the
    locale are handled; what is left to the subclass is where translations come from. On its
    own it is already a complete translator that answers every message with itself — which is
    what makes it a fallback when no catalogue has an answer.
    """

    _locale: str | None = None

    def set_locale(self, locale: str) -> None:
        """Make ``locale`` the one ``trans`` falls to when a call names none."""
        self._locale = locale

    def get_locale(self) -> str:
        """Return the current locale, ``en`` until one is set."""
        return self._locale or "en"

    def trans(
        self,
        id: str | None,  # noqa: A002 — the name every translator call uses.
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        """Return the message with its parameters written in, one plural form chosen.

        See :meth:`~xtr_translation_contracts.translator_interface.TranslatorInterface.trans`
        for the plural syntax. Without a number under ``%count%`` the message is returned
        whole, parameters replaced; the count may be an int, a float, a
        :class:`~decimal.Decimal` or a numeric string.

        Raises:
            InvalidArgumentError: If no plural form covers the count.
        """
        del domain  # the mixin reads no catalogues, so there is no domain to pick from
        if id is None or id == "":
            return ""

        resolved: dict[str, object] = {
            name: value.trans(self, locale) if isinstance(value, TranslatableInterface) else value
            for name, value in (parameters or {}).items()
        }

        number = _as_number(resolved.get("%count%"))
        if number is None:
            return replace_parameters(id, resolved)

        return self._choose_plural_form(id, resolved, number, locale or self.get_locale())

    def _choose_plural_form(
        self,
        message_id: str,
        parameters: Mapping[str, object],
        number: float,
        locale: str,
    ) -> str:
        """The form whose interval covers ``number``, else the one the locale's rules pick."""
        forms = _forms_of(message_id)

        standard_forms: list[str] = []
        for raw_form in forms:
            form = raw_form.replace("||", "|").strip()
            matched = _INTERVAL.match(form)
            if matched:
                selected = _interval_selects(matched, number)
                if selected is not None:
                    return replace_parameters(selected, parameters)
                continue
            labeled = _LABEL.match(form)
            standard_forms.append(labeled.group("message") if labeled else form)

        position = self.get_pluralization_rule(number, locale)
        if position < len(standard_forms):
            return replace_parameters(standard_forms[position], parameters)

        # A lone standard form answers every count: fixed-value messages are written that way.
        if len(forms) == 1 and standard_forms:
            return replace_parameters(standard_forms[0], parameters)

        # Whole counts read naturally in the refusal; an infinite or not-a-number one has no
        # whole part to show, so it is written as it is rather than crashing the refusal.
        count_text = str(int(number)) if isfinite(number) else str(number)
        raise InvalidArgumentError(
            f'Unable to choose a translation for "{message_id}" with locale "{locale}" for '
            f'value "{count_text}". Double check that this translation has the correct '
            'plural options (e.g. "There is one apple|There are %count% apples").'
        )

    def get_pluralization_rule(self, number: float, locale: str) -> int:
        """Return the position of the plural form ``locale`` uses for ``number``.

        The rules are derived from code of Zend Framework (2010-09-25), which is subject to
        the new BSD license (http://framework.zend.com/license/new-bsd).
        Copyright (c) 2005-2010 Zend Technologies USA Inc. (http://www.zend.com)
        """
        magnitude = abs(number)
        family = (
            locale.rpartition("_")[0]
            if locale not in {"pt_BR", "en_US_POSIX"} and len(locale) > 3
            else locale
        )

        match family:
            case (
                "af"
                | "bn"
                | "bg"
                | "ca"
                | "da"
                | "de"
                | "el"
                | "en"
                | "en_US_POSIX"
                | "eo"
                | "es"
                | "et"
                | "eu"
                | "fa"
                | "fi"
                | "fo"
                | "fur"
                | "fy"
                | "gl"
                | "gu"
                | "ha"
                | "he"
                | "hu"
                | "is"
                | "it"
                | "ku"
                | "lb"
                | "ml"
                | "mn"
                | "mr"
                | "nah"
                | "nb"
                | "ne"
                | "nl"
                | "nn"
                | "no"
                | "oc"
                | "om"
                | "or"
                | "pa"
                | "pap"
                | "ps"
                | "pt"
                | "so"
                | "sq"
                | "sv"
                | "sw"
                | "ta"
                | "te"
                | "tk"
                | "ur"
                | "zu"
            ):
                return 0 if magnitude == 1 else 1
            case (
                "am"
                | "bh"
                | "fil"
                | "fr"
                | "gun"
                | "hi"
                | "hy"
                | "ln"
                | "mg"
                | "nso"
                | "pt_BR"
                | "ti"
                | "wa"
            ):
                return 0 if magnitude < 2 else 1
            case "be" | "bs" | "hr" | "ru" | "sh" | "sr" | "uk":
                whole = int(magnitude)
                if whole % 10 == 1 and whole % 100 != 11:
                    return 0
                if 2 <= whole % 10 <= 4 and (whole % 100 < 10 or whole % 100 >= 20):
                    return 1
                return 2
            case "cs" | "sk":
                if magnitude == 1:
                    return 0
                return 1 if 2 <= magnitude <= 4 else 2
            case "ga":
                if magnitude == 1:
                    return 0
                return 1 if magnitude == 2 else 2
            case "lt":
                whole = int(magnitude)
                if whole % 10 == 1 and whole % 100 != 11:
                    return 0
                if whole % 10 >= 2 and (whole % 100 < 10 or whole % 100 >= 20):
                    return 1
                return 2
            case "sl":
                whole = int(magnitude)
                if whole % 100 == 1:
                    return 0
                if whole % 100 == 2:
                    return 1
                return 2 if whole % 100 in {3, 4} else 3
            case "mk":
                return 0 if int(magnitude) % 10 == 1 else 1
            case "mt":
                whole = int(magnitude)
                if magnitude == 1:
                    return 0
                if magnitude == 0 or 1 < whole % 100 < 11:
                    return 1
                return 2 if 10 < whole % 100 < 20 else 3
            case "lv":
                if magnitude == 0:
                    return 0
                whole = int(magnitude)
                return 1 if whole % 10 == 1 and whole % 100 != 11 else 2
            case "pl":
                whole = int(magnitude)
                if magnitude == 1:
                    return 0
                if 2 <= whole % 10 <= 4 and (whole % 100 < 12 or whole % 100 > 14):
                    return 1
                return 2
            case "cy":
                if magnitude == 1:
                    return 0
                if magnitude == 2:
                    return 1
                return 2 if magnitude in {8, 11} else 3
            case "ro":
                whole = int(magnitude)
                if magnitude == 1:
                    return 0
                if magnitude == 0 or 0 < whole % 100 < 20:
                    return 1
                return 2
            case "ar":
                whole = int(magnitude)
                if magnitude == 0:
                    return 0
                if magnitude == 1:
                    return 1
                if magnitude == 2:
                    return 2
                if 3 <= whole % 100 <= 10:
                    return 3
                return 4 if 11 <= whole % 100 <= 99 else 5
            case _:
                return 0
