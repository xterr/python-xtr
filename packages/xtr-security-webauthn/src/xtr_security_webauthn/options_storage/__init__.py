"""Where a ceremony's options wait between the request issuing them and the response.

An :class:`OptionsItem` is what waits: the options, the user they were issued
for, the firewall and ceremony they belong to, and when they end. An
:class:`OptionsStorageInterface` keeps it, and hands it back once:
:class:`SessionOptionsStorage` in the request's session, the default, and
:class:`CacheOptionsStorage` in a cache pool, claimed under a lock — the one
storage whose taking is atomic.
"""

from __future__ import annotations

from .cache_options_storage import CacheOptionsStorage
from .options_item import OptionsItem
from .options_storage_interface import OptionsStorageInterface
from .session_options_storage import SessionOptionsStorage

__all__ = [
    "CacheOptionsStorage",
    "OptionsItem",
    "OptionsStorageInterface",
    "SessionOptionsStorage",
]
