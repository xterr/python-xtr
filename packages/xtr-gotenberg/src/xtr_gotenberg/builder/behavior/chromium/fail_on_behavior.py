"""When Gotenberg refuses to make a document of a page that did not load as it should."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import ConsoleMessageType

__all__ = ["FailOnBehavior"]

_FAIL_ON_HTTP_STATUS_CODES: Final = "failOnHttpStatusCodes"
_FAIL_ON_RESOURCE_HTTP_STATUS_CODES: Final = "failOnResourceHttpStatusCodes"
_IGNORE_RESOURCE_HTTP_STATUS_DOMAINS: Final = "ignoreResourceHttpStatusDomains"
_FAIL_ON_RESOURCE_LOADING_FAILED: Final = "failOnResourceLoadingFailed"
_IGNORE_RESOURCE_LOADING_FAILED_DOMAINS: Final = "ignoreResourceLoadingFailedDomains"
_FAIL_ON_CONSOLE_EXCEPTIONS: Final = "failOnConsoleExceptions"
_FAIL_ON_CONSOLE_MESSAGE_TYPES: Final = "failOnConsoleMessageTypes"


class FailOnBehavior(BuilderInterface, ABC):
    """The failures of a page that make Gotenberg answer 409 rather than a document.

    A page that half loaded — its data answered 500, an image was missing, a script threw —
    would otherwise make a document silently lacking what failed. Lists are sent as JSON
    arrays, flags as ``true`` or ``false``.

    A status code stands for itself, or for a hundred of them: ``499`` is 400 to 499,
    ``599`` is 500 to 599. A domain covers its subdomains.
    """

    @configuration_node
    def fail_on_http_status_codes(self, *status_codes: int) -> Self:
        """Give the statuses of the page itself that fail the request, in place of any before.

        Gotenberg fails on ``499`` and ``599`` unless told. Unlike the other lists, none at
        all is sent as it is, so a page answering with any status is made into a document.

        Args:
            *status_codes: The statuses, each a code or a hundred of them.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_FAIL_ON_HTTP_STATUS_CODES, status_codes)
        return self

    @configuration_node
    def fail_on_resource_http_status_codes(self, *status_codes: int) -> Self:
        """Give the statuses of the resources the page loads that fail the request.

        Args:
            *status_codes: The statuses, each a code or a hundred of them, in place of any
                given before. None at all fails on none.

        Returns:
            This builder.
        """
        return self._set_fail_on_list(_FAIL_ON_RESOURCE_HTTP_STATUS_CODES, status_codes)

    @configuration_node
    def ignore_resource_http_status_domains(self, *domains: str) -> Self:
        """Give the domains whose resources' statuses never fail the request.

        Args:
            *domains: The domains, ``sentry-cdn.com``, in place of any given before. None at
                all ignores none.

        Returns:
            This builder.
        """
        return self._set_fail_on_list(_IGNORE_RESOURCE_HTTP_STATUS_DOMAINS, domains)

    @configuration_node
    def fail_on_resource_loading_failed(self, fail: bool = True) -> Self:
        """Say whether a resource the network fails to load fails the request.

        A refused or dropped connection, or a host that does not resolve, counts; a timeout or
        a certificate error does not.

        Args:
            fail: Whether it fails the request.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_FAIL_ON_RESOURCE_LOADING_FAILED, fail)
        return self

    @configuration_node
    def ignore_resource_loading_failed_domains(self, *domains: str) -> Self:
        """Give the domains whose resources failing to load never fail the request.

        Args:
            *domains: The domains, ``sentry.io``, in place of any given before. None at all
                ignores none.

        Returns:
            This builder.
        """
        return self._set_fail_on_list(_IGNORE_RESOURCE_LOADING_FAILED_DOMAINS, domains)

    @configuration_node
    def fail_on_console_exceptions(self, fail: bool = True) -> Self:
        """Say whether a JavaScript exception the page throws fails the request.

        Args:
            fail: Whether it fails the request.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_FAIL_ON_CONSOLE_EXCEPTIONS, fail)
        return self

    @configuration_node
    def fail_on_console_message_types(self, *message_types: ConsoleMessageType) -> Self:
        """Give the kinds of console message that fail the request when the page writes one.

        Args:
            *message_types: The kinds, in place of any given before. None at all fails on
                none.

        Returns:
            This builder.
        """
        return self._set_fail_on_list(_FAIL_ON_CONSOLE_MESSAGE_TYPES, message_types)

    def _set_fail_on_list(self, field: str, values: tuple[int | str, ...]) -> Self:
        """Send ``values`` as the JSON array ``field``; none at all, leave the field out."""
        if values:
            self.get_body_bag().set(field, values)
        else:
            self.get_body_bag().unset(field)
        return self
