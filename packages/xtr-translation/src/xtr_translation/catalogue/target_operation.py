"""The target catalogue's messages, the source's text winning where both have one."""

from __future__ import annotations

from typing import final, override

from .abstract_operation import AbstractOperation

__all__ = ["TargetOperation"]


@final
class TargetOperation(AbstractOperation):
    """Brings the source in line with the target.

    * all: the target's messages
    * new: the target's messages the source lacks
    * obsolete: the source's messages the target lacks

    A message both catalogues hold keeps the source's text. Updating translation files with
    what an extraction found, dropping what the code no longer uses, is this operation.

    Whether a catalogue holds a message is asked through its fallbacks too: a source message
    the target only has through a fallback catalogue is not obsolete, and a target message the
    source has through one is not new. That is why the batches are worked out message by
    message rather than as differences between the two catalogues' own messages.

    Example:
        >>> from xtr_translation.message_catalogue import MessageCatalogue
        >>> operation = TargetOperation(
        ...     MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        ...     MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
        ... )
        >>> operation.get_messages("messages"), operation.get_obsolete_messages("messages")
        ({'a': 'old_a', 'c': 'new_c'}, {'b': 'old_b'})
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _process_domain(self, domain: str) -> None:
        valid: dict[str, str] = {}
        new: dict[str, str] = {}
        obsolete: dict[str, str] = {}
        self._adopt_target_catalogue_metadata(domain)
        for message_id, message in self._source.all(domain).items():
            if self._target.has(message_id, domain):
                valid[message_id] = message
                self._keep(self._source, message_id, message, domain)
            else:
                obsolete[message_id] = message
        for message_id, message in self._target.all(domain).items():
            if not self._source.has(message_id, domain):
                valid[message_id] = message
                new[message_id] = message
                self._keep(self._target, message_id, message, domain)
        self._messages[domain] = {"all": valid, "new": new, "obsolete": obsolete}
