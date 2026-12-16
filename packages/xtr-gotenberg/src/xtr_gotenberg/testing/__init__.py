"""Testing what an application asks Gotenberg for, without a Gotenberg server.

A :class:`GotenbergClientAsserter` takes the place of the Gotenberg client: given to a
builder, or put in the place of the application's client, it records every request — its
route, its headers, the parts of its form as the wire carries them — answers each as
Gotenberg would, and checks what they held::

    asserter = GotenbergClientAsserter(b"%PDF-1.7", "invoice.pdf")

    # ... the application makes its invoice through a builder sending to the asserter ...

    asserter.assert_endpoint_called("forms/chromium/convert/html")
    asserter.assert_form_field_equals("landscape", "true")
    asserter.assert_header_equals("Gotenberg-Output-Filename", "invoice")

Each request is a :class:`RecordedCall` holding :class:`RecordedPart` values, which a test
reads or checks directly. :func:`mock_file_result` makes the result a file builder hands
back, for a test standing in for the builder itself.

Nothing here needs a test framework: each check raises :class:`AssertionError`, and the
package itself never imports this module.
"""

from __future__ import annotations

from .gotenberg_client_asserter import GotenbergClientAsserter
from .mock_file_result import mock_file_result
from .recorded_call import RecordedCall
from .recorded_part import RecordedPart

__all__ = [
    "GotenbergClientAsserter",
    "RecordedCall",
    "RecordedPart",
    "mock_file_result",
]
