"""Serving the fixture's application, and driving a sign-in through it as a browser does.

Nothing here is a double: a kernel builds the container with the second step's
bundle, ``setup`` mounts the routes on a real application, and a client drives
it over ASGI, keeping the cookies a browser keeps. The application is served
over https, so the cookies the firewall marks secure travel back.

The pages answer in JSON, so a test reads what a browser would be shown:
the login page names the error its last attempt failed with, the code form
what it asks for, and each signed-in page the user — and the token — the
request carries.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Annotated, Final, cast
from urllib.parse import urlsplit

import httpx
from fastapi import Body, FastAPI, Request
from xtr_dependency_injection import Injected, Kernel, ServiceLocator
from xtr_http_kernel import setup
from xtr_http_kernel.testing import override_services
from xtr_http_message_contracts import ServerRequestInterface
from xtr_mailer.bundle import MailerBundle
from xtr_security_core.authentication.token.token_interface import TokenInterface
from xtr_security_core.exception import AccessDeniedError
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_csrf.csrf_token_manager_interface import CsrfTokenManagerInterface
from xtr_security_http import (
    AuthenticationUtils,
    CurrentToken,
    CurrentUser,
    SecurityRequestAttributes,
)
from xtr_security_http.parked_session import parked_session_of

from tests.fixtures.two_factor_firewalls.bundle import FakeProvidersBundle
from tests.fixtures.two_factor_firewalls.config import (
    EMAIL_CSRF_ENV,
    EMAIL_ENV,
    EMAIL_WITHOUT_RESEND_ENV,
    ENROLLMENT_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
    ENROLLMENT_PAGE,
    ENROLLMENT_WHITELISTED_ENV,
    JSON_BACKUP_CODES_ENV,
    PASSWORD,
    REAL_FACTORS_ENV,
    SHARED_CONTEXT_ENV,
    TRUSTED_DEVICE_ENV,
    TRUSTED_DEVICE_WITHOUT_SECRET_ENV,
)
from tests.support.factor_change_guards import SecondFactorDemandingBundle
from tests.support.providers import CODE
from xtr_security_two_factor import (
    BackupCodeManagerInterface,
    EmailResendContext,
    EmailResendForm,
    TotpEnrollment,
    TwoFactorEnrollmentContext,
    TwoFactorEnrollmentForm,
    TwoFactorForm,
    TwoFactorFormContext,
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Hashable, Mapping

__all__ = [
    "LOGIN_PATH",
    "TWO_FACTOR_FORM_PATH",
    "fixture_kernel",
    "log_in",
    "path_of",
    "route_the_sign_in_forms",
    "served_application",
    "serving",
    "submit_code",
]

#: Where the login form lives.
LOGIN_PATH: Final = "/login"

#: Where the code form lives.
TWO_FACTOR_FORM_PATH: Final = "/2fa"

_FIXTURE: Final = "tests.fixtures.two_factor_firewalls"

#: The environments offering the package's own factors rather than the fixture's.
_REAL_FACTOR_ENVS: Final = (REAL_FACTORS_ENV, TRUSTED_DEVICE_ENV, TRUSTED_DEVICE_WITHOUT_SECRET_ENV)

#: The environments serving the step's own enrolment routes.
_ENROLLMENT_ENVS: Final = (
    ENROLLMENT_ENV,
    ENROLLMENT_WHITELISTED_ENV,
    ENROLLMENT_MULTI_FACTOR_ENV,
    ENROLLMENT_KEY_HELD_ENV,
    ENROLLMENT_OWN_GUARD_ENV,
)

#: The environments sending codes by email, through the mailer bundle.
_EMAIL_ENVS: Final = (EMAIL_ENV, EMAIL_CSRF_ENV, EMAIL_WITHOUT_RESEND_ENV, *_ENROLLMENT_ENVS)


def fixture_kernel(env: str = "test") -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(
        _FIXTURE,
        env=env,
        # The fixture's environments include ones the kernel does not name,
        # where debug would otherwise default to off with a warning.
        debug=True,
        bundles={
            TwoFactorBundle: {"all": True},
            FakeProvidersBundle: {
                "all": True,
                **dict.fromkeys((*_REAL_FACTOR_ENVS, *_EMAIL_ENVS), False),
            },
            MailerBundle: dict.fromkeys(_EMAIL_ENVS, True),
            SecondFactorDemandingBundle: {ENROLLMENT_OWN_GUARD_ENV: True},
        },
        concurrent_scoped_access=True,
    )


def served_application(env: str = "test", *, csrf: bool = False) -> FastAPI:
    """Return the fixture's application, built in ``env``.

    With ``csrf``, the login page and the code form mint the forgery token
    their forms carry. Where the package's own factors are offered, the pages
    a signed-in user enrols in them through are routed too; where users may
    trust a browser, so are the pages telling whether a sign-in skipped its
    step and asking for a re-authentication; where two firewalls share one
    security context, so are the second firewall's code form and the page it
    opens to anyone signed in. Where codes are sent by email, the code form
    tells what it offers to send the code again.
    """
    app = FastAPI()
    _route_the_forms(app, csrf=csrf, email=env in _EMAIL_ENVS)
    _route_the_pages(app)
    if env in _REAL_FACTOR_ENVS:
        _route_the_enrolments(app)
    if env == JSON_BACKUP_CODES_ENV:
        _route_the_backup_codes(app)
    if env == TRUSTED_DEVICE_ENV:
        _route_the_trust(app)
    if env == SHARED_CONTEXT_ENV:
        _route_the_other_step(app)
    if env in _ENROLLMENT_ENVS:
        _route_the_enrolment_page(app)
    setup(app, fixture_kernel(env))
    return app


@asynccontextmanager
async def serving(
    app: FastAPI,
    overrides: Mapping[type | tuple[type, Hashable], object] | None = None,
) -> AsyncGenerator[httpx.AsyncClient]:
    """Serve ``app`` for one application life with ``overrides``, and yield a browser."""
    with override_services(app, dict(overrides or {})):
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app, raise_app_exceptions=False)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="https://testserver",
            ) as client:
                yield client


async def log_in(
    client: httpx.AsyncClient,
    username: str = "ada",
    *,
    remember: bool = False,
    csrf_token: str | None = None,
    check_path: str = "/login_check",
) -> httpx.Response:
    """Submit the login form as ``username``, the way a browser posts it."""
    form = {"_username": username, "_password": PASSWORD}
    if remember:
        form["_remember_me"] = "1"
    if csrf_token is not None:
        form["_csrf_token"] = csrf_token
    return await client.post(check_path, data=form)


async def submit_code(
    client: httpx.AsyncClient,
    code: str = CODE,
    *,
    csrf_token: str | None = None,
    trusted: bool = False,
    check_path: str = "/2fa_check",
) -> httpx.Response:
    """Submit the code form with ``code``, the way a browser posts it, trusting it when told."""
    form = {"_auth_code": code}
    if csrf_token is not None:
        form["_csrf_token"] = csrf_token
    if trusted:
        form["_trusted"] = "1"
    return await client.post(check_path, data=form)


def path_of(response: httpx.Response) -> str:
    """Return the path a redirect sends the browser to."""
    assert response.status_code in {302, 303}, f"{response.status_code}: {response.text}"
    return urlsplit(response.headers["location"]).path


def _with_state_bag(request: Request, served: ServerRequestInterface) -> ServerRequestInterface:
    """Return the served message carrying the state bag the firewall parked what it learned on."""
    state = cast("dict[str, object]", request.scope["state"])
    return served.with_attribute(SecurityRequestAttributes.STATE_BAG, state)


async def _last_error(request: Request, served: ServerRequestInterface) -> str | None:
    """Return the public text the last sign-in attempt failed with, forgetting it."""
    error = await AuthenticationUtils(
        _with_state_bag(request, served),
    ).get_last_authentication_error()
    return None if error is None else error.get_message_key()


def _form_fields(form: TwoFactorFormContext) -> dict[str, object]:
    """Return what the code form shows."""
    return {
        "provider": form.provider_name,
        "others": list(form.other_provider_names),
        "error": None if form.error is None else form.error.get_message_key(),
        "code_field": form.auth_code_parameter_name,
        "action": form.check_path,
        "logout": form.logout_path,
        "csrf_token_id": form.csrf_token_id,
        "trusted_option": form.display_trusted_option,
    }


def route_the_sign_in_forms(app: FastAPI) -> None:
    """Route the login page and the code form, as a deployment renders them."""

    @app.get(LOGIN_PATH)
    async def login_page(
        request: Request,
        served: Injected[ServerRequestInterface],
    ) -> dict[str, object]:
        return {"error": await _last_error(request, served)}

    @app.get(TWO_FACTOR_FORM_PATH)
    async def two_factor_form(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    ) -> dict[str, object]:
        return _form_fields(form)


def _resend_fields(resend: EmailResendContext) -> dict[str, object]:
    """Return what the code form shows of sending the code again."""
    return {
        "path": resend.path,
        "available_in": resend.available_in,
        "resent": resend.resent,
        "send_failed": resend.send_failed,
        "recipient": resend.recipient,
        "csrf_token_id": resend.csrf_token_id,
        "csrf_parameter": resend.csrf_parameter_name,
    }


def _route_the_email_forms(app: FastAPI, *, csrf: bool) -> None:
    """Route the login page and a code form offering to send the code again."""

    @app.get(LOGIN_PATH)
    async def login_page_of_codes_by_email(
        request: Request,
        served: Injected[ServerRequestInterface],
        csrf_token_managers: Injected[ServiceLocator[CsrfTokenManagerInterface]],
    ) -> dict[str, object]:
        page: dict[str, object] = {"error": await _last_error(request, served)}
        if csrf:
            manager = await csrf_token_managers.get(None)
            page["csrf_token"] = (await manager.get_token("authenticate")).get_value()
        return page

    @app.get(TWO_FACTOR_FORM_PATH)
    async def code_form_offering_to_send_again(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
        resend: Annotated[EmailResendContext, EmailResendForm()],
        csrf_token_managers: Injected[ServiceLocator[CsrfTokenManagerInterface]],
    ) -> dict[str, object]:
        page = {**_form_fields(form), "resend": _resend_fields(resend)}
        if form.csrf_token_id is not None:
            manager = await csrf_token_managers.get(None)
            page["csrf_token"] = (await manager.get_token(form.csrf_token_id)).get_value()
        return page


def _route_the_forms(app: FastAPI, *, csrf: bool, email: bool = False) -> None:
    """Route the login pages and the code form, minting their forgery tokens when told to."""

    @app.get("/other/login")
    async def other_login_page(
        request: Request,
        served: Injected[ServerRequestInterface],
    ) -> dict[str, object]:
        return {"error": await _last_error(request, served)}

    if email:
        _route_the_email_forms(app, csrf=csrf)
        return
    if not csrf:
        route_the_sign_in_forms(app)
        return

    @app.get(LOGIN_PATH)
    async def login_page_with_its_token(
        request: Request,
        served: Injected[ServerRequestInterface],
        csrf_token_manager: Injected[CsrfTokenManagerInterface],
    ) -> dict[str, object]:
        token = await csrf_token_manager.get_token("authenticate")
        return {"error": await _last_error(request, served), "csrf_token": token.get_value()}

    @app.get(TWO_FACTOR_FORM_PATH)
    async def two_factor_form_with_its_token(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
        csrf_token_manager: Injected[CsrfTokenManagerInterface],
    ) -> dict[str, object]:
        token_id = cast("str", form.csrf_token_id)
        token = await csrf_token_manager.get_token(token_id)
        return {**_form_fields(form), "csrf_token": token.get_value()}


def _signed_in_as(token: TokenInterface) -> dict[str, object]:
    """Return what a page tells of the sign-in ``token`` stands for."""
    user = cast("UserInterface", token.get_user())
    return {
        "user": user.get_user_identifier(),
        "user_class": type(user).__name__,
        "token": type(token).__name__,
        "proofs": sorted(token.get_authentication_proofs()),
    }


def _route_the_pages(app: FastAPI) -> None:
    """Route the pages a sign-in reaches, each telling who the request carries."""

    @app.get("/")
    async def home(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return _signed_in_as(token)

    @app.get("/account")
    async def account(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return _signed_in_as(token)

    @app.get("/public")
    async def public_page(
        user: Annotated[UserInterface | None, CurrentUser(optional=True)],
    ) -> dict[str, object]:
        return {"user": None if user is None else user.get_user_identifier()}

    @app.get("/signed-in")
    async def signed_in_page(
        user: Annotated[UserInterface, CurrentUser()],
    ) -> dict[str, object]:
        return {"user": user.get_user_identifier()}

    @app.get("/public/admin")
    async def administration() -> dict[str, object]:
        # Open to anyone by its rule, the page refuses all but administrators itself.
        raise AccessDeniedError("Only an administrator may see this page.")

    @app.get("/other/home")
    async def other_home(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return _signed_in_as(token)

    @app.post("/api/login")
    async def api_signed_in(
        user: Annotated[UserInterface, CurrentUser()],
    ) -> dict[str, object]:
        return {"user": user.get_user_identifier()}

    @app.get("/api/me")
    async def api_me(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        return _signed_in_as(token)


def _route_the_enrolments(app: FastAPI) -> None:
    """Route the pages a fully signed-in user enrols an app and is issued backup codes through."""

    @app.post("/account/totp")
    async def begin_totp(
        user: Annotated[UserInterface, CurrentUser()],
        enrollment: Injected[TotpEnrollment],
    ) -> dict[str, object]:
        state = await enrollment.begin(user)
        return {"uri": state.provisioning_uri, "secret": state.secret}

    @app.post("/account/totp/confirm")
    async def confirm_totp(
        user: Annotated[UserInterface, CurrentUser()],
        enrollment: Injected[TotpEnrollment],
        code: Annotated[str, Body(embed=True)],
    ) -> dict[str, object]:
        return {"confirmed": await enrollment.confirm(user, code)}

    _route_the_backup_codes(app)


def _route_the_backup_codes(app: FastAPI) -> None:
    """Route the page a fully signed-in user is issued backup codes through."""

    @app.post("/account/backup-codes")
    async def issue_backup_codes(
        user: Annotated[UserInterface, CurrentUser()],
        backup_code_manager: Injected[BackupCodeManagerInterface],
    ) -> dict[str, object]:
        return {"codes": list(await backup_code_manager.generate(user))}


def _route_the_trust(app: FastAPI) -> None:
    """Route the page telling how a sign-in went, and the one asking for a re-authentication."""

    @app.get("/account/sign-in")
    async def sign_in(token: Annotated[TokenInterface, CurrentToken()]) -> dict[str, object]:
        trusted = token.has_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE)
        return {
            "trusted_device": token.get_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE)
            if trusted
            else None,
            "proofs": sorted(token.get_authentication_proofs()),
        }

    @app.post("/public/re-authentication")
    async def re_authentication(
        request: Request,
        served: Injected[ServerRequestInterface],
    ) -> dict[str, object]:
        # What an authorization server's prompt step leaves in the session as it
        # sends a signed-in end-user to sign in afresh.
        session = parked_session_of(_with_state_bag(request, served))
        assert session is not None
        await session.set(
            SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, "oidc_prompt_login"
        )
        return {"asked": True}


def _route_the_other_step(app: FastAPI) -> None:
    """Route the code form of ``other``, and its page open to anyone signed in."""

    @app.get("/other/2fa")
    async def other_two_factor_form(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    ) -> dict[str, object]:
        return _form_fields(form)

    @app.get("/other/signed-in")
    async def other_signed_in_page(
        user: Annotated[UserInterface, CurrentUser()],
    ) -> dict[str, object]:
        return {"user": user.get_user_identifier()}


def _route_the_enrolment_page(app: FastAPI) -> None:
    """Route the page a signed-in user manages their factors on, as an application renders it."""

    @app.get(ENROLLMENT_PAGE)
    async def enrolment_page(
        page: Annotated[TwoFactorEnrollmentContext, TwoFactorEnrollmentForm()],
        csrf_token_managers: Injected[ServiceLocator[CsrfTokenManagerInterface]],
    ) -> dict[str, object]:
        manager = await csrf_token_managers.get(None)
        token = await manager.get_token(page.csrf_token_id)
        return {
            "status": page.status.to_document(),
            "paths": dict(page.paths),
            "recent": page.recent,
            "second_factor_required": page.second_factor_required,
            "action": page.action,
            "outcome": page.outcome,
            "error": page.error,
            "retry_after": page.retry_after,
            "backup_codes": list(page.backup_codes),
            "totp_provisioning_uri": page.totp_provisioning_uri,
            "totp_secret": page.totp_secret,
            "csrf_parameter": page.csrf_parameter_name,
            "csrf_token": token.get_value(),
        }
