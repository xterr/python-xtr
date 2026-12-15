"""The declarations a builder writes on its own methods.

``configuration_node`` declares a setter an option the application may configure a default
for; ``normalize_payload`` and ``normalize_headers`` declare the method that writes a form
field or a header Gotenberg does not read as the builder holds it::

    class CookieBehavior(BuilderInterface, ABC):
        @configuration_node
        def cookies(self, cookies: Sequence[Cookie]) -> Self:
            self.get_body_bag().set("cookies", list(cookies))
            return self

        @normalize_payload("cookies")
        def _normalize_cookies(
            self, field: str, cookies: Sequence[Cookie]
        ) -> Iterator[tuple[str, object]]:
            yield field, [cookie.to_json() for cookie in cookies]

Each only marks the method. What a builder class declares — on itself, its parents and its
mixins — is read once, the first time one of its builders needs it.
"""

from __future__ import annotations

from .configuration_node import configuration_node
from .normalize_headers import normalize_headers
from .normalize_payload import normalize_payload

__all__ = ["configuration_node", "normalize_headers", "normalize_payload"]
