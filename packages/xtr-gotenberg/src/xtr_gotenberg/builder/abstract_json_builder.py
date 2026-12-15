"""What every builder of a route answering with JSON shares: the result it hands back."""

from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, Final, Never, override

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.result import GotenbergJsonResult

from .abstract_builder import AbstractBuilder

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

__all__ = ["AbstractJsonBuilder"]

_ANSWERED_HERE: Final = (
    "A read route answers with what it found at once, and Gotenberg refuses a webhook on it: "
    "ask for it with generate()"
)


# Abstract through its metaclass, as the builder it derives from is: a behaviour mixed in
# puts ``ABC`` among its bases where this class could not have it.
class AbstractJsonBuilder(AbstractBuilder[GotenbergJsonResult, Never], metaclass=ABCMeta):
    """A builder of a route that reads the files it is sent and answers with what it found.

    :meth:`generate` hands back a :class:`GotenbergJsonResult`: one JSON object keyed by the
    name of each file. Such a route makes no file, so there is nothing for a webhook to
    receive — Gotenberg answers a request naming one with a 400 — and
    :meth:`generate_async` is refused before anything is sent.

    A subclass still names its route and declares its options.
    """

    @override
    async def generate_async(self) -> Never:
        """Refuse: a read route answers at once, and never at a webhook.

        Raises:
            InvalidBuilderConfigurationError: Always, before anything is prepared, checked
                or sent.
        """
        raise InvalidBuilderConfigurationError(_ANSWERED_HERE)

    @override
    def _file_result(self, response: HttpResponseInterface) -> GotenbergJsonResult:
        """Make of ``response`` what the route found in each file, read when asked for."""
        return GotenbergJsonResult(response)

    @override
    def _async_result(self, response: HttpResponseInterface) -> Never:
        """Refuse, as :meth:`generate_async` does before any answer could reach here.

        Raises:
            InvalidBuilderConfigurationError: Always.
        """
        raise InvalidBuilderConfigurationError(_ANSWERED_HERE)
