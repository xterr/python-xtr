"""The stored trusted browser a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from .abstract_trusted_device import AbstractTrustedDevice

__all__ = ["TrustedDevice"]


class TrustedDevice(AbstractTrustedDevice):
    """A trusted browser, with exactly what the second step needs.

    The default behind the ``trusted_device.classname`` setting, and the
    class the shipped table is mapped to. It adds nothing: a deployment that
    needs more extends
    :class:`~xtr_security_two_factor.model.abstract_trusted_device.AbstractTrustedDevice`
    or this class and names the result in that setting.
    """
