"""The endpoints an application serves the second step's own routes through.

Each is a service the bundle builds from the deployment's configuration, and
each takes the request being served and the response to answer with as HTTP
messages — so what reads a request and fills in a response knows nothing of the
web framework underneath. The route loaders in
:mod:`xtr_security_two_factor.routing` contribute the endpoints calling them;
an application replaces one by registering its own definition of the type.

- :class:`EmailCodeResendController` — a pending sign-in's emailed code, sent
  again.
"""

from __future__ import annotations

from .email_code_resend_controller import EmailCodeResendController

__all__ = ["EmailCodeResendController"]
