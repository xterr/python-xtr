"""Something a template relies on was not there when it was rendered."""

from __future__ import annotations

from .jinja_error import JinjaError

__all__ = ["JinjaRuntimeError"]


class JinjaRuntimeError(JinjaError, RuntimeError):
    """Something a template relies on was not there when it was rendered.

    The template and the code are fine; what the template reached for at render time
    was missing — a service only a unit of work holds, asked for outside one, or a
    variable whose package the application did not install.
    """
