"""The factory of the provider that keeps nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import UnsupportedSchemeError

from .abstract_provider_factory import AbstractProviderFactory
from .null_provider import NullProvider

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .dsn import Dsn
    from .provider_interface import ProviderInterface

__all__ = ["NullProviderFactory"]


@final
class NullProviderFactory(AbstractProviderFactory):
    """Builds a :class:`NullProvider` for a ``null://`` DSN."""

    __slots__ = ()

    @override
    def create(self, dsn: Dsn) -> ProviderInterface:
        """Build a null provider; any host, credential or option is ignored.

        Raises:
            UnsupportedSchemeError: If the scheme is not ``null``.
        """
        if dsn.scheme == "null":
            return NullProvider()
        raise UnsupportedSchemeError(dsn.scheme, "null", self._get_supported_schemes())

    @override
    def _get_supported_schemes(self) -> Sequence[str]:
        return ("null",)
