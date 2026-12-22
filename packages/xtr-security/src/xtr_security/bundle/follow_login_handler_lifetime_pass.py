"""Giving the wrapper of an application's login handler that handler's lifetime.

A login answers through the application's own success or failure handler by
way of a wrapper the security bundle registers per firewall: it hands the
handler the login's target settings and the firewall's name. The wrapper is
registered before the application's services are known, so it cannot be
given a lifetime then — and a wrapper kept as a singleton could not depend on
a handler the application keeps per request. This pass gives every wrapper the
lifetime of the handler it wraps, once the application's services and their
autoconfiguration rules are settled: a singleton handler is wrapped once, a
scoped or transient one each time it is.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from xtr_security.factory.login_handlers import LOGIN_HANDLER_TAG

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder

__all__ = ["FollowLoginHandlerLifetimePass"]


@final
class FollowLoginHandlerLifetimePass:
    """Gives every wrapper of an application's login handler that handler's lifetime.

    The security bundle registers this after the autoconfiguration rules,
    which may set a handler's lifetime, have run.
    """

    __slots__ = ()

    def process(self, builder: ContainerBuilder) -> None:
        """Give each tagged wrapper the lifetime of the handler it names.

        A handler named by an alias is followed to the service it points at.
        One that is not registered is left alone: the container names the
        missing service when it compiles the wrapper that asks for it.
        """
        for (service, qualifier), tags in builder.find_tagged_service_ids(
            LOGIN_HANDLER_TAG
        ).items():
            handler = cast("type", tags[0]["service"])
            if not builder.has(handler):
                continue
            wrapper = builder.get_definition(service, qualifier)
            wrapper.lifetime = builder.find_definition(handler).lifetime
