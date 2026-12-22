"""Telling whether a redirect target a configuration names has a shape a redirect can carry."""

from __future__ import annotations

from xtr_dependency_injection.config.env_placeholder import env_placeholders_in
from xtr_dependency_injection.exception import ParameterNotFoundError
from xtr_dependency_injection.parameter_bag import ParameterBag
from xtr_security_http.util import is_redirect_target

__all__ = ["is_configured_redirect_target"]


def is_configured_redirect_target(value: object) -> bool:
    """Tell whether a configuration may name ``value`` as a redirect target.

    A path opening with one ``/`` or an absolute ``http(s)`` URL qualifies —
    see :func:`~xtr_security_http.util.is_redirect_target` — and so does a
    value the container has yet to read, whose shape cannot be weighed: one
    holding an environment placeholder, or a ``%name%`` parameter reference.
    A reference is told the way the container reads one — a ``%%`` is an
    escaped ``%``, not a reference — by resolving ``value`` against no
    parameters at all. Once the container reads either, it rebuilds the
    configuration and the whole value is weighed again — a parameter reference
    as the container is built, a value read from the environment as a request
    first builds the firewall, failing every request through it if the value
    is no target. Anything but a string — a parameter resolved to a number,
    say — is none.
    """
    if not isinstance(value, str):
        return False
    if env_placeholders_in(value):
        return True
    try:
        _ = ParameterBag().resolve_value(value)
    except ParameterNotFoundError:
        return True
    return is_redirect_target(value)
