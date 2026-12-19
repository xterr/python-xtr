"""The shop's sign-in and account pages: Jinja templates, rendered from what a marker hands over.

Three pages, each rendered from what a marker hands it, the way the packages document their
own: the login page, whose template mints the form login's forgery token with
``csrf_token()``; the code form, from what ``TwoFactorForm()`` gives it; and the passkey
management page, from what ``PasskeyManagement()`` does — the passkeys as the list route
answers them, what the browser's signal calls take, and where each route is mounted, found by
the endpoint it calls.

Each template, under ``templates/``, extends ``layout.html.j2``, which loads the frontend
build's entry; the passkey management page loads an entry of its own beside it. The scripts
are the build's, running the passkey ceremonies through the browser's own WebAuthn API, and
every request they send is ``application/json``: that exact content type is the routes' proof
the page sent it.
Nothing here renders an enrolment page beside the second step's routes: they answer JSON
themselves, so a script drives them directly.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from xtr_dependency_injection import Injected
from xtr_jinja import TemplateRendererInterface
from xtr_security_http import LogoutUrlGenerator
from xtr_security_two_factor import TwoFactorForm, TwoFactorFormContext
from xtr_security_webauthn.decorator import PasskeyManagement, PasskeyManagementContext

__all__ = ["router"]

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
async def login_page(renderer: Injected[TemplateRendererInterface]) -> HTMLResponse:
    """Render the form login's form, beside the button signing in with a passkey."""
    return HTMLResponse(await renderer.render("security/login.html.j2"))


@router.get("/2fa", response_class=HTMLResponse)
async def two_factor_form(
    form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    renderer: Injected[TemplateRendererInterface],
) -> HTMLResponse:
    """Render the second step's code form: the provider asked for, and the last error."""
    return HTMLResponse(await renderer.render("security/two_factor.html.j2", {"form": form}))


@router.get("/account/passkeys", response_class=HTMLResponse)
async def passkeys_page(
    context: Annotated[PasskeyManagementContext, PasskeyManagement()],
    logout_url_generator: Injected[LogoutUrlGenerator],
    renderer: Injected[TemplateRendererInterface],
) -> HTMLResponse:
    """Render the passkey management page: the list, and what changes it."""
    page = await renderer.render(
        "account/passkeys.html.j2",
        {
            "passkeys": context.passkeys,
            "paths": dict(context.paths),
            "signal": dict(context.signal or {}),
            "logout": await logout_url_generator.get_logout_form(),
        },
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})
