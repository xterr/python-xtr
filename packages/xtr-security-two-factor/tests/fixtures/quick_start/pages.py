"""The quick start's pages: the login page, the code form, the home page and the enrolment pages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from fastapi import Body
from xtr_dependency_injection import Injected
from xtr_security_core.user.user_interface import UserInterface
from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_security_http import CurrentUser, LogoutUrlGenerator

from xtr_security_two_factor import (
    BackupCodeManagerInterface,
    TotpEnrollment,
    TwoFactorForm,
    TwoFactorFormContext,
)

if TYPE_CHECKING:
    from fastapi import FastAPI

__all__ = ["route_the_pages"]


def route_the_pages(app: FastAPI) -> None:
    """Route the pages of the quick start on ``app``."""

    @app.get("/login")
    async def login_page(
        csrf_token_manager: Injected[CsrfTokenManagerInterface],
    ) -> dict[str, str]:
        token = await csrf_token_manager.get_token("authenticate")
        return {"csrf_token": token.get_value()}

    @app.get("/2fa")
    async def two_factor_form(
        form: Annotated[TwoFactorFormContext, TwoFactorForm()],
        csrf_token_manager: Injected[CsrfTokenManagerInterface],
    ) -> dict[str, object]:
        csrf_token = None
        if form.csrf_token_id is not None:
            csrf_token = (await csrf_token_manager.get_token(form.csrf_token_id)).get_value()
        return {
            "provider": form.provider_name,
            "error": None if form.error is None else form.error.get_message_key(),
            "action": form.check_path,
            "code_field": form.auth_code_parameter_name,
            "trusted_field": form.trusted_parameter_name if form.display_trusted_option else None,
            "csrf_field": form.csrf_parameter_name,
            "csrf_token": csrf_token,
        }

    @app.get("/")
    async def home(
        user: Annotated[UserInterface, CurrentUser()],
        logout_url_generator: Injected[LogoutUrlGenerator],
    ) -> dict[str, object]:
        return {
            "user": user.get_user_identifier(),
            "logout": await logout_url_generator.get_logout_form(),
        }

    @app.post("/account/totp")
    async def begin_totp(
        user: Annotated[UserInterface, CurrentUser()],
        enrollment: Injected[TotpEnrollment],
    ) -> dict[str, str]:
        state = await enrollment.begin(user)
        return {"uri": state.provisioning_uri, "secret": state.secret}

    @app.post("/account/totp/confirm")
    async def confirm_totp(
        user: Annotated[UserInterface, CurrentUser()],
        enrollment: Injected[TotpEnrollment],
        code: Annotated[str, Body(embed=True)],
    ) -> dict[str, bool]:
        return {"confirmed": await enrollment.confirm(user, code)}

    @app.post("/account/backup-codes")
    async def issue_backup_codes(
        user: Annotated[UserInterface, CurrentUser()],
        backup_code_manager: Injected[BackupCodeManagerInterface],
    ) -> dict[str, list[str]]:
        return {"codes": list(await backup_code_manager.generate(user))}
