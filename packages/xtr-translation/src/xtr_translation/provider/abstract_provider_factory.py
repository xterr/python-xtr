"""The base of a provider factory: scheme matching and the credentials every service asks for."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, override

from xtr_translation.exception import IncompleteDsnError

from .provider_factory_interface import ProviderFactoryInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from .dsn import Dsn
    from .provider_interface import ProviderInterface

__all__ = ["AbstractProviderFactory"]


class AbstractProviderFactory(ProviderFactoryInterface, ABC):
    """A provider factory that serves a fixed list of schemes.

    A subclass names its schemes and builds its provider; reading the user and password goes
    through :meth:`_get_user` and :meth:`_get_password`, whose errors name the DSN by scheme
    and host alone, so a credential never reaches an error message.
    """

    @override
    @abstractmethod
    def create(self, dsn: Dsn) -> ProviderInterface:
        """Build the provider ``dsn`` describes."""

    @override
    def supports(self, dsn: Dsn) -> bool:
        return dsn.scheme in self._get_supported_schemes()

    @abstractmethod
    def _get_supported_schemes(self) -> Sequence[str]:
        """Return the schemes this factory serves."""

    def _get_user(self, dsn: Dsn) -> str:
        """Return the DSN's user.

        Raises:
            IncompleteDsnError: If the DSN has no user.
        """
        if dsn.user is None:
            raise IncompleteDsnError("User is not set.", f"{dsn.scheme}://{dsn.host}")
        return dsn.user

    def _get_password(self, dsn: Dsn) -> str:
        """Return the DSN's password.

        Raises:
            IncompleteDsnError: If the DSN has no password.
        """
        if dsn.password is None:
            raise IncompleteDsnError("Password is not set.", f"{dsn.scheme}://{dsn.host}")
        return dsn.password
