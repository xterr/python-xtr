"""The response listeners writing the policy and the browser security headers.

The content security policy is written by a function the container fills on
every call, since it reads the request's own nonce and hashes; every other
header is written by a listener that holds nothing of a request, and is
shared by all of them. The bundle registers each one only when its header is
configured.
"""

from __future__ import annotations

from .clickjacking_listener import ClickjackingListener
from .content_security_policy_listener import (
    NONCE_STATE_KEY,
    PRIORITY,
    write_content_security_policy,
)
from .content_type_listener import ContentTypeListener
from .cross_origin_isolation_listener import CrossOriginIsolationListener
from .permissions_policy_listener import PermissionsPolicyListener
from .referrer_policy_listener import ReferrerPolicyListener

__all__ = [
    "NONCE_STATE_KEY",
    "PRIORITY",
    "ClickjackingListener",
    "ContentTypeListener",
    "CrossOriginIsolationListener",
    "PermissionsPolicyListener",
    "ReferrerPolicyListener",
    "write_content_security_policy",
]
