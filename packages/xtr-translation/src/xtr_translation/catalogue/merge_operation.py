"""Every message of two catalogues, the source's text winning."""

from __future__ import annotations

from typing import final, override

from .abstract_operation import AbstractOperation

__all__ = ["MergeOperation"]


@final
class MergeOperation(AbstractOperation):
    """Merges the target into the source.

    * all: the messages of either catalogue
    * new: the target's messages the source lacks
    * obsolete: none — a merge drops nothing

    A message both catalogues hold keeps the source's text. Updating translation files with
    what an extraction found, while keeping every message already there, is a merge.

    Example:
        >>> from xtr_translation.message_catalogue import MessageCatalogue
        >>> operation = MergeOperation(
        ...     MessageCatalogue("en", {"messages": {"a": "old_a", "b": "old_b"}}),
        ...     MessageCatalogue("en", {"messages": {"a": "new_a", "c": "new_c"}}),
        ... )
        >>> operation.get_messages("messages"), operation.get_new_messages("messages")
        ({'a': 'old_a', 'b': 'old_b', 'c': 'new_c'}, {'c': 'new_c'})
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _process_domain(self, domain: str) -> None:
        valid: dict[str, str] = {}
        new: dict[str, str] = {}
        self._adopt_target_catalogue_metadata(domain)
        for message_id, message in self._source.all(domain).items():
            valid[message_id] = message
            self._keep(self._source, message_id, message, domain)
        for message_id, message in self._target.all(domain).items():
            if not self._source.has(message_id, domain):
                valid[message_id] = message
                new[message_id] = message
                self._keep(self._target, message_id, message, domain)
        self._messages[domain] = {"all": valid, "new": new, "obsolete": {}}
