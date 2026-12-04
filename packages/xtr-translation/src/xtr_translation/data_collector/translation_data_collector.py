"""Every message a profiled request translated, and how each resolved."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final

from xtr_http_kernel.data_collector import RequestTrace

from xtr_translation.data_collector_translator import DataCollectorTranslator

if TYPE_CHECKING:
    from xtr_http_kernel.data_collector import ProfiledRequest

    from xtr_translation.translator import Translator

__all__ = ["TranslationDataCollector"]

_NAME: Final = "translation"

_SHOWN: Final = 80
"""The length a translation is cut to in the panel."""


@final
class TranslationDataCollector:
    """Keeps the messages the request translated, merged by locale, domain and id.

    The data-collecting translator hands every record to :meth:`record`, which keeps it in a
    trace the collector starts as each profiled request arrives — so concurrent requests
    never see each other's messages, and an unprofiled one records nothing. The trace is read
    once everything has been sent, so a message translated while the body streamed is there
    too.
    """

    __slots__ = ("_trace", "_translator")

    def __init__(self, translator: Translator) -> None:
        """Report ``translator``'s locale, fallback locales and global parameters."""
        self._translator = translator
        self._trace: RequestTrace[dict[str, object]] = RequestTrace("translation_messages")

    @property
    def name(self) -> str:
        """``"translation"``."""
        return _NAME

    def begin_request(self) -> None:
        """Start recording the request that just arrived."""
        self._trace.begin()

    def record(self, message: dict[str, object]) -> None:
        """Keep ``message``, when a profiled request is recorded."""
        self._trace.record(message)

    def collect(self, profiled: ProfiledRequest) -> dict[str, object]:
        """Return the locale the request translated into, its fallbacks and global parameters."""
        del profiled
        return {
            "locale": self._translator.get_locale(),
            "fallback_locales": self._translator.get_fallback_locales(),
            "global_parameters": {
                name: str(value) for name, value in self._translator.get_global_parameters().items()
            },
        }

    def late_collect(self, data: dict[str, object], profiled: ProfiledRequest) -> dict[str, object]:
        """Add every message the request translated, each once, with how often it was asked."""
        del profiled
        merged: dict[tuple[object, object, object], dict[str, object]] = {}
        for message in self._trace.entries():
            key = (message["locale"], message["domain"], message["id"])
            parameters = {name: str(value) for name, value in _parameters(message).items()}
            if key in merged:
                entry = merged[key]
                entry["count"] = _count(entry) + 1
                _parameter_lists(entry).append(parameters)
                continue
            translation = str(message["translation"])
            merged[key] = {
                **message,
                "translation": translation[:_SHOWN] + ("…" if len(translation) > _SHOWN else ""),
                "parameters": [parameters],
                "count": 1,
            }
        messages = list(merged.values())
        return {
            **data,
            "messages": messages,
            "count_defines": _counted(messages, DataCollectorTranslator.MESSAGE_DEFINED),
            "count_missings": _counted(messages, DataCollectorTranslator.MESSAGE_MISSING),
            "count_fallbacks": _counted(messages, DataCollectorTranslator.MESSAGE_EQUALS_FALLBACK),
        }


def _parameters(message: dict[str, object]) -> dict[str, object]:
    parameters = message.get("parameters")
    # The data-collecting translator records the call's parameters as a dict of its own.
    return dict(cast("dict[str, object]", parameters)) if isinstance(parameters, dict) else {}


def _count(entry: dict[str, object]) -> int:
    count = entry["count"]
    return count if isinstance(count, int) else 0


def _parameter_lists(entry: dict[str, object]) -> list[dict[str, str]]:
    # Set by late_collect itself, as a list of each call's parameters.
    return cast("list[dict[str, str]]", entry["parameters"])


def _counted(messages: list[dict[str, object]], state: int) -> int:
    return sum(1 for message in messages if message["state"] == state)
