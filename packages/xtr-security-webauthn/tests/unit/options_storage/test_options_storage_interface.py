"""Where a ceremony's options wait for its response."""

from __future__ import annotations

from xtr_cache import ArrayAdapter
from xtr_lock import InMemoryStore, LockFactory

from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage


def test_the_session_storage_satisfies_it() -> None:
    assert isinstance(SessionOptionsStorage(), OptionsStorageInterface)


def test_the_cache_storage_satisfies_it() -> None:
    storage = CacheOptionsStorage(ArrayAdapter(), LockFactory(InMemoryStore()))

    assert isinstance(storage, OptionsStorageInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), OptionsStorageInterface)
