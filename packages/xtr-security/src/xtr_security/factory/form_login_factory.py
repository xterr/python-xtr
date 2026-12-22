"""The factory that builds a firewall's form login from configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_security_core.user.user_provider_interface import (  # noqa: TC002 -- a factory signature the container reads
    UserProviderInterface,
)
from xtr_security_http import HttpUtils
from xtr_security_http.authentication.authentication_failure_handler_interface import (  # noqa: TC002 -- a factory signature the container reads
    AuthenticationFailureHandlerInterface,
)
from xtr_security_http.authentication.authentication_success_handler_interface import (  # noqa: TC002 -- a factory signature the container reads
    AuthenticationSuccessHandlerInterface,
)

from xtr_security.bundle.authenticator_configs import FormLoginConfig
from xtr_security.exception import InvalidConfigurationError

from ._qualified import qualified
from .authenticator_factory_interface import AuthenticatorFactoryInterface
from .login_handlers import (
    failure_handler_options,
    register_failure_handler,
    register_success_handler,
    success_handler_options,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey

__all__ = ["FormLoginFactory"]


@final
class FormLoginFactory(AuthenticatorFactoryInterface):
    """Builds a :class:`~xtr_security_http.FormLoginAuthenticator` from configuration.

    The form is rendered at the configured login path and submitted to the
    check path; a failed login is stored on the session and redirected back
    to the page, a successful one answered by the target ladder — the
    default pair of handlers, or the application's own pair wrapped in the
    custom pair when the configuration names them. The redirect to the login
    page is a real entry point: an unauthenticated request is sent there to
    prove itself.
    """

    __slots__ = ()

    @property
    @override
    def key(self) -> str:
        """Name this kind of authenticator ``form_login``."""
        return "form_login"

    @property
    @override
    def priority(self) -> int:
        """Run at the default priority; other authenticators order around it."""
        return 0

    @property
    @override
    def config_type(self) -> type:
        """Build instances of :class:`FormLoginConfig`."""
        return FormLoginConfig

    def entry_point_kind(self, config: object) -> str:
        """Answer that the redirect to the login page is a real entry point."""
        del config
        return "real"

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        """Register the login's handlers and the authenticator over them."""
        del builder
        settings = cast("FormLoginConfig", config)
        if user_provider is None:
            raise InvalidConfigurationError(
                f'A form login on the firewall "{firewall_name}" needs a user provider; '
                f"name one on the firewall.",
            )

        success_key = register_success_handler(
            services,
            firewall_name,
            "form_login",
            options=success_handler_options(settings),
            handler=settings.success_handler,
        )
        failure_key = register_failure_handler(
            services,
            firewall_name,
            "form_login",
            options=failure_handler_options(settings),
            handler=settings.failure_handler,
        )
        return (
            _register_authenticator(
                services, firewall_name, settings, user_provider, success_key, failure_key
            ),
        )


def _register_authenticator(  # noqa: PLR0913, PLR0917 -- one login from its firewall's parts
    services: ServiceConfigurator,
    firewall_name: str,
    settings: FormLoginConfig,
    user_provider: ServiceKey,
    success_key: ServiceKey,
    failure_key: ServiceKey,
) -> ServiceKey:
    """Register the authenticator over the firewall's provider and handlers.

    Built per request: the provider it holds may be one of the request's
    services, a repository over the session of the request's unit of work.
    """
    from xtr_security_http import (  # noqa: PLC0415 -- the family's login import
        FormLoginAuthenticator,
    )

    options = {
        "login_path": settings.login_path,
        "check_path": settings.check_path,
        "username_parameter": settings.username_parameter,
        "password_parameter": settings.password_parameter,
        "post_only": settings.post_only,
        "form_only": settings.form_only,
        "enable_csrf": settings.enable_csrf,
        "csrf_parameter": settings.csrf_parameter,
        "csrf_token_id": settings.csrf_token_id,
    }

    def form_login_authenticator(
        http_utils: HttpUtils,
        provider: UserProviderInterface,
        success_handler: object,
        failure_handler: object,
    ) -> FormLoginAuthenticator:
        return FormLoginAuthenticator(
            http_utils,
            provider,
            cast("AuthenticationSuccessHandlerInterface", success_handler),
            cast("AuthenticationFailureHandlerInterface", failure_handler),
            options,
        )

    form_login_authenticator.__annotations__ = {
        "http_utils": HttpUtils,
        "provider": qualified(user_provider),
        "success_handler": qualified(success_key),
        "failure_handler": qualified(failure_key),
        "return": FormLoginAuthenticator,
    }
    form_login_authenticator.__name__ = f"form_login_authenticator_{firewall_name}"
    form_login_authenticator.__qualname__ = form_login_authenticator.__name__
    return services.set(form_login_authenticator, qualifier=firewall_name, lifetime="scoped").key
