"""The shop's sign-in and account pages: forms rendered in HTML, driven by a script.

Three pages, each rendered from what a marker hands it, the way the packages document their
own: the login page mints the form login's forgery token itself, the code form reads what
`TwoFactorForm()` gives it, and the passkey management page what `PasskeyManagement()` does —
the passkeys as the list route answers them, what the browser's signal calls take, and where
each route is mounted, found by the endpoint it calls.

The script is @simplewebauthn/browser, loaded from a CDN as an ES module — no build — and
every request it sends is `application/json`: that exact content type is the routes' proof the
page sent it. Nothing here renders an enrolment page beside the second step's routes: they
answer JSON themselves, so the pages' script drives them directly.
"""

from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from xtr_dependency_injection import Injected
from xtr_security_csrf import CsrfTokenManagerInterface
from xtr_security_http import LogoutUrlGenerator
from xtr_security_two_factor import TwoFactorForm, TwoFactorFormContext
from xtr_security_webauthn.decorator import PasskeyManagement, PasskeyManagementContext

__all__ = ["router"]

#: Where the browser loads @simplewebauthn/browser from: a CDN, so the example
#: ships no npm build. The exact-JSON rule is the routes' only proof a page sent
#: a request, so the module is loaded over https like the package warns. The
#: library names its Signal API one call, sendSignal, since v14.
_BROWSER_MODULE = "https://esm.sh/@simplewebauthn/browser@14"

#: The helper every script shares: post JSON, answer the status with the document.
_POST_HELPER = """
  async function post(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return { status: response.status, body: await response.json() };
  }
"""

#: The login page's script: the passkey sign-in of the shop firewall, usernameless.
#: Its options and check paths are the firewall's configured ones; a usernameless
#: sign-in is the default a page should offer, the package's decoys answering a
#: username-first one for a user holding no passkey.
_LOGIN_SCRIPT = f"""
  <script type="module">
    import {{ startAuthentication }} from "{_BROWSER_MODULE}";
{_POST_HELPER}
    window.signIn = async () => {{
      const options = await post("/login/passkey/options", {{}});
      const credential = await startAuthentication({{ optionsJSON: options.body }});
      return await post("/login/passkey/check", credential);
    }};
    document.getElementById("passkey").addEventListener("click", async (event) => {{
      event.preventDefault();
      const answer = await window.signIn();
      const shown = document.getElementById("answer");
      if (answer.status === 200) {{
        window.location = answer.body.target_path;
        shown.textContent = answer.body.status;
      }} else {{
        shown.textContent = JSON.stringify(answer.body);
      }}
    }});
  </script>
"""

#: The passkey management page's script: register, list, remove — and the Signal API
#: calls that tell the browser a credential went, from the page's own signal block.
_PASSKEYS_SCRIPT = f"""
  <script type="module">
    import {{ sendSignal, startRegistration }}
      from "{_BROWSER_MODULE}";
{_POST_HELPER}
    const paths = JSON.parse(document.getElementById("paths").textContent);
    const signal = JSON.parse(document.getElementById("signal").textContent);
    window.paths = paths;
    async function tell() {{
      // What the browser's signal calls take, from the page's own signal block:
      // every credential still accepted, so a browser drops the ones removed.
      await sendSignal({{
        signalName: "allAcceptedCredentials",
        rpID: signal.rp_id,
        userID: signal.user_id,
        allAcceptedCredentialIDs: signal.all_accepted_credential_ids,
      }});
    }}
    window.addPasskey = async (label) => {{
      const options = await post(paths.webauthn_registration_options, {{}});
      const credential = await startRegistration({{ optionsJSON: options.body }});
      return await post(paths.webauthn_registration_result, {{ credential, label }});
    }};
    window.listPasskeys = async () => (await fetch(paths.webauthn_passkey_list)).json();
    window.removePasskey = async (id) => {{
      const answer = await post(paths.webauthn_passkey_remove, {{ credential_id: id }});
      if (answer.status === 200) {{
        // Tell the browser the credential went, so it offers it no more.
        await sendSignal({{
          signalName: "unknownCredential",
          rpID: signal.rp_id,
          userID: signal.user_id,
          credentialID: id,
        }});
      }}
      return answer;
    }};
    window.tell = tell;
  </script>
"""

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
async def login_page(csrf_token_manager: Injected[CsrfTokenManagerInterface]) -> HTMLResponse:
    """Render the form login's form, beside the button signing in with a passkey."""
    token = (await csrf_token_manager.get_token("authenticate")).get_value()
    return HTMLResponse(
        f"""<!doctype html>
        <html lang="en"><head><title>Sign in — The Bookshop</title></head>
        <body>
        <h1>Sign in</h1>
        <form method="post" action="/login_check">
          <input type="hidden" name="_csrf_token" value="{token}">
          <label>Email
            <input type="email" name="_username" autocomplete="username webauthn"></label>
          <label>Password
            <input type="password" name="_password" autocomplete="current-password"></label>
          <button type="submit">Sign in</button>
        </form>
        <button type="button" id="passkey">Sign in with a passkey</button>
        <p id="answer"></p>
        {_LOGIN_SCRIPT}
        </body></html>""",
    )


@router.get("/2fa", response_class=HTMLResponse)
async def two_factor_form(
    form: Annotated[TwoFactorFormContext, TwoFactorForm()],
    csrf_token_manager: Injected[CsrfTokenManagerInterface],
) -> HTMLResponse:
    """Render the second step's code form: the provider asked for, and the last error."""
    token = (
        None
        if form.csrf_token_id is None
        else (await csrf_token_manager.get_token(form.csrf_token_id)).get_value()
    )
    error = "An error" if form.error is not None else ""
    message = "" if form.error is None else form.error.get_message_key()
    return HTMLResponse(
        f"""<!doctype html>
        <html lang="en"><head><title>The second step — The Bookshop</title></head>
        <body>
        <h1>The code from your authenticator app</h1>
        <p>{error} {message}</p>
        <form method="post" action="{form.check_path}">
          <input type="hidden" name="{form.csrf_parameter_name}" value="{token}">
          <label>Code <input type="text" name="{form.auth_code_parameter_name}"
            inputmode="numeric" autocomplete="one-time-code"></label>
          <button type="submit">Check the code</button>
        </form>
        </body></html>""",
    )


@router.get("/account/passkeys", response_class=HTMLResponse)
async def passkeys_page(
    context: Annotated[PasskeyManagementContext, PasskeyManagement()],
    logout_url_generator: Injected[LogoutUrlGenerator],
) -> HTMLResponse:
    """Render the passkey management page: the list, and what changes it."""
    logout = await logout_url_generator.get_logout_form()
    logout_fields = "".join(
        f'<input type="hidden" name="{name}" value="{value}">'
        for name, value in logout["fields"].items()
    )
    listed = "".join(
        "<li>"
        f"{passkey['label']} — {passkey['id']}"
        f" (syncable: {passkey['syncable']}, synced: {passkey['synced']}"
        f", current: {passkey['current']})"
        "</li>"
        for passkey in context.passkeys
    )
    paths_json = json.dumps(dict(context.paths))
    signal_json = json.dumps(dict(context.signal or {}))
    return HTMLResponse(
        f"""<!doctype html>
        <html lang="en"><head><title>Your passkeys — The Bookshop</title></head>
        <body>
        <h1>Your passkeys</h1>
        <ul id="the-passkeys">{listed}</ul>
        <form method="post" action="{logout["action"]}">{logout_fields}
          <button type="submit">Sign out</button>
        </form>
        <script type="application/json" id="paths">{paths_json}</script>
        <script type="application/json" id="signal">{signal_json}</script>
        {_PASSKEYS_SCRIPT}
        </body></html>""",
        headers={"Cache-Control": "no-store"},
    )
