"""The xtr-dependency-injection bundle for xtr-csp.

List :class:`CspBundle` and configure it with :class:`CspConfig`: the
responses the application sends then carry its content security policy and
the browser security headers it chose.
"""

from __future__ import annotations

from .clickjacking_config import ClickjackingConfig
from .cross_origin_isolation_config import CrossOriginIsolationConfig
from .cross_origin_path_config import CrossOriginPathConfig
from .csp_bundle import REPORT_FILTER_TAG, CspBundle
from .csp_config import CspConfig
from .report_endpoint_config import ReportEndpointConfig

__all__ = [
    "REPORT_FILTER_TAG",
    "ClickjackingConfig",
    "CrossOriginIsolationConfig",
    "CrossOriginPathConfig",
    "CspBundle",
    "CspConfig",
    "ReportEndpointConfig",
]
