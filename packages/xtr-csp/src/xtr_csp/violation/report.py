"""One breach of a content security policy, as a browser reported it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Self, cast, final

from xtr_csp.exception import InvalidReportError

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["Report"]

_CSP_VIOLATION: Final = "csp-violation"


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Report:
    """One breach of a content security policy, as a browser reported it.

    Browsers report in two formats — the legacy ``application/csp-report``
    body a ``report-uri`` receives, and the ``application/reports+json`` batch
    a ``report-to`` group receives — and both are read into this one shape.
    A field the browser left out, or sent as ``null``, is ``None``.

    A report is a hint, never evidence: anyone may post one, with any content.

    Attributes:
        document_uri: The page whose policy was breached.
        referrer: The page that led to it.
        blocked_uri: What was blocked — a URL, or a keyword such as
            ``inline`` or ``eval``.
        effective_directive: The directive that blocked it.
        violated_directive: The directive as the legacy format names it; the
            Reporting API sends none.
        original_policy: The whole policy the page was sent.
        disposition: ``enforce``, or ``report`` for a report-only policy.
        status_code: The status the page was answered with.
        source_file: The script that caused the breach.
        line_number: The line of the script.
        column_number: The column of the script.
        script_sample: The first characters of the blocked inline code.
    """

    document_uri: str | None = None
    referrer: str | None = None
    blocked_uri: str | None = None
    effective_directive: str | None = None
    violated_directive: str | None = None
    original_policy: str | None = None
    disposition: str | None = None
    status_code: int | None = None
    source_file: str | None = None
    line_number: int | None = None
    column_number: int | None = None
    script_sample: str | None = None

    @classmethod
    def from_legacy(cls, data: Mapping[str, object]) -> Self:
        """Read a legacy ``{"csp-report": {...}}`` body, its fields named in kebab case.

        A browser that names no effective directive is reporting the
        violated one, whose first word is the directive's name.

        Raises:
            InvalidReportError: When the body holds no ``csp-report`` object,
                or a field of it has the wrong type.
        """
        found = data.get("csp-report")
        if not isinstance(found, Mapping):
            raise InvalidReportError('the body holds no "csp-report" object')
        fields = _Fields(cast("Mapping[str, object]", found))
        violated = fields.text("violated-directive")
        effective = fields.text("effective-directive")
        if effective is None and violated is not None:
            effective = violated.partition(" ")[0] or None
        return cls(
            document_uri=fields.text("document-uri"),
            referrer=fields.text("referrer"),
            blocked_uri=fields.text("blocked-uri"),
            effective_directive=effective,
            violated_directive=violated,
            original_policy=fields.text("original-policy"),
            disposition=fields.text("disposition"),
            status_code=fields.number("status-code"),
            source_file=fields.text("source-file"),
            line_number=fields.number("line-number"),
            column_number=fields.number("column-number"),
            script_sample=fields.text("script-sample"),
        )

    @classmethod
    def from_reporting_api(cls, items: Sequence[object]) -> tuple[Self, ...]:
        """Read the policy violations of a Reporting API batch, its fields named in camel case.

        A batch may carry reports of other types to the same endpoint —
        deprecations, interventions — which are left out.

        Raises:
            InvalidReportError: When an item is not an object, a violation
                holds no ``body`` object, or a field of it has the wrong type.
        """
        reports: list[Self] = []
        for item in items:
            if not isinstance(item, Mapping):
                raise InvalidReportError("a report of the batch is not an object")
            report = cast("Mapping[str, object]", item)
            if report.get("type") != _CSP_VIOLATION:
                continue
            body = report.get("body")
            if not isinstance(body, Mapping):
                raise InvalidReportError(f'a "{_CSP_VIOLATION}" report holds no "body" object')
            fields = _Fields(cast("Mapping[str, object]", body))
            reports.append(
                cls(
                    document_uri=fields.text("documentURL"),
                    referrer=fields.text("referrer"),
                    blocked_uri=fields.text("blockedURL"),
                    effective_directive=fields.text("effectiveDirective"),
                    original_policy=fields.text("originalPolicy"),
                    disposition=fields.text("disposition"),
                    status_code=fields.number("statusCode"),
                    source_file=fields.text("sourceFile"),
                    line_number=fields.number("lineNumber"),
                    column_number=fields.number("columnNumber"),
                    script_sample=fields.text("sample"),
                )
            )
        return tuple(reports)


@final
class _Fields:
    """The fields of one report, each read as the type it must be or refused."""

    __slots__ = ("_fields",)

    def __init__(self, fields: Mapping[str, object]) -> None:
        self._fields = fields

    def text(self, key: str) -> str | None:
        value = self._fields.get(key)
        if value is None or isinstance(value, str):
            return value
        raise InvalidReportError(f'"{key}" is not a string')

    def number(self, key: str) -> int | None:
        value = self._fields.get(key)
        if value is None or (isinstance(value, int) and not isinstance(value, bool)):
            return value
        raise InvalidReportError(f'"{key}" is not a whole number')
