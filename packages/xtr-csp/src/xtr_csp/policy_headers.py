"""Which responses carry the content security policy, and the headers it is written in."""

from __future__ import annotations

# The container reads the constructor's annotations when it checks the arguments the
# bundle gives it, so the types they name stay importable here.
from collections.abc import Mapping, Sequence  # noqa: TC003 -- read at runtime, as above
from typing import TYPE_CHECKING, Final, final

from .directive_set import DirectiveSet  # noqa: TC001 -- read at runtime, as above

if TYPE_CHECKING:
    from starlette.datastructures import Headers, MutableHeaders
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["PolicyHeaders"]

_ENFORCE: Final = "content-security-policy"
_REPORT_ONLY: Final = "content-security-policy-report-only"
_REPORTING_ENDPOINTS: Final = "reporting-endpoints"


@final
class PolicyHeaders:
    """The application's policies, and the rules for which responses carry them.

    Built once from configuration and shared by every request: what belongs to
    one request — its nonce, its hashes — is handed to :meth:`write` by the
    caller. A response that already carries a policy keeps its own, since
    whatever wrote it knew that page better than a policy for every page does.

    A redirect carries none: the browser renders nothing of it, so a policy
    there only costs bytes.
    """

    __slots__ = ("_content_types", "_enforce", "_hosts", "_report", "_reporting_endpoints")

    def __init__(
        self,
        enforce: DirectiveSet,
        report: DirectiveSet,
        *,
        hosts: Sequence[str] = (),
        content_types: Sequence[str] = (),
        reporting_endpoints: Mapping[str, str] | None = None,
    ) -> None:
        """Write ``enforce`` and ``report`` on the responses ``hosts`` and ``content_types`` allow.

        Args:
            enforce: The policy the browser enforces; one with no directive
                is not sent.
            report: The policy the browser only reports breaches of; one with
                no directive is not sent.
            hosts: The hosts whose responses carry the policies, matched
                exactly; none means every host.
            content_types: The media types of the responses that carry them;
                none means every type.
            reporting_endpoints: Each reporting group a ``report-to``
                directive may name, mapped to the URL its reports go to.
        """
        self._enforce = enforce
        self._report = report
        self._hosts = frozenset(host.lower() for host in hosts)
        self._content_types = frozenset(media_type.lower() for media_type in content_types)
        self._reporting_endpoints = dict(reporting_endpoints or {})

    def applies(
        self, request: ServerRequestInterface, response_headers: Headers, status: int
    ) -> bool:
        """Tell whether the response to ``request`` carries the policies.

        Args:
            request: The request being answered; its host is matched.
            response_headers: The response's headers; its media type, without
                parameters, is matched.
            status: The status the response starts with.
        """
        if 300 <= status < 400:  # noqa: PLR2004 -- the redirection class of statuses
            return False
        if self._hosts and request.get_uri().get_host() not in self._hosts:
            return False
        if not self._content_types:
            return True
        media_type = response_headers.get("content-type", "").split(";", 1)[0]
        return media_type.strip().lower() in self._content_types

    def write(self, headers: MutableHeaders, signatures: Mapping[str, Sequence[str]]) -> None:
        """Write each policy, and the reporting endpoints, into ``headers`` unless already there.

        Args:
            headers: The response's headers, written in place.
            signatures: The quoted nonces and hashes the page's inline code
                needs, under ``script-src`` and ``style-src``.
        """
        for name, policy in ((_ENFORCE, self._enforce), (_REPORT_ONLY, self._report)):
            value = policy.build_header_value(signatures)
            if value and name not in headers:
                headers[name] = value
        if self._reporting_endpoints and _REPORTING_ENDPOINTS not in headers:
            headers[_REPORTING_ENDPOINTS] = ", ".join(
                f'{group}="{url}"' for group, url in self._reporting_endpoints.items()
            )

    def needs_nonce(self) -> bool:
        """Tell whether either policy would carry a nonce in a script or style directive.

        One restricting inline code does, unless each of its script and style
        directives — ``default-src`` among them, for those it leaves out — is
        ``'none'`` alone, which no nonce may open, or already runs every inline
        script. A response whose policy carries no nonce mints none, and so
        stays cacheable.
        """
        return self._enforce.accepts_signatures() or self._report.accepts_signatures()
