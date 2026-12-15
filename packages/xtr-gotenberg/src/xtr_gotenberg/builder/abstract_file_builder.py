"""What every builder of a route that makes a file shares: the results it hands back."""

from __future__ import annotations

from abc import ABCMeta
from typing import TYPE_CHECKING, override

from xtr_gotenberg.result import GotenbergAsyncResult, GotenbergFileResult

from .abstract_builder import AbstractBuilder

if TYPE_CHECKING:
    from xtr_http_client_contracts import HttpResponseInterface

__all__ = ["AbstractFileBuilder"]


# Abstract through its metaclass, as the builder it derives from is: a behaviour mixed in
# puts ``ABC`` among its bases where this class could not have it.
class AbstractFileBuilder(
    AbstractBuilder[GotenbergFileResult, GotenbergAsyncResult], metaclass=ABCMeta
):
    """A builder of a route that answers with a file: a conversion, a screenshot, an operation.

    :meth:`generate` hands back the file as a :class:`GotenbergFileResult`, read by the
    processor the builder was given and passed on to a browser as its file name said.
    :meth:`generate_async` hands back Gotenberg's acknowledgement, a
    :class:`GotenbergAsyncResult`, once Gotenberg gave it.

    A subclass still names its route and declares its options.
    """

    @override
    async def generate_async(self) -> GotenbergAsyncResult:
        """Send the request for Gotenberg to answer later, to the webhook the builder names.

        Gotenberg acknowledges the request at once and delivers the file itself. Only the
        webhook headers are checked before it does: what is wrong with the form or the
        files is reported to the webhook's events URL, never here.

        Returns:
            Gotenberg's acknowledgement.

        Raises:
            ClientError: When Gotenberg answered with something else than its
                acknowledgement — a 400 for a webhook header it cannot read, the file
                itself from a server that ignored the webhook.
            InvalidBuilderConfigurationError: When the request names no webhook, both its
                URLs, or holds a value that cannot be sent.
            MissingRequiredFieldError: When the request lacks what its route needs.
            JsonEncodingError: When a value sent as JSON cannot be written as JSON.
            VersionCompatibilityError: When the server is older than this library talks to.
                Nothing is sent in any of these four cases.
        """
        result = await super().generate_async()
        # An acknowledgement has no body to read: checked and let go of here, it does not
        # hold the connection it came through.
        await result.ensure_accepted()

        return result

    @override
    def _file_result(self, response: HttpResponseInterface) -> GotenbergFileResult:
        """Make of ``response`` the file it carries, read by the builder's processor."""
        return GotenbergFileResult(response, self._processor, self._disposition)

    @override
    def _async_result(self, response: HttpResponseInterface) -> GotenbergAsyncResult:
        """Make of ``response`` Gotenberg's acknowledgement."""
        return GotenbergAsyncResult(response)
