# The step's own routes

## Mounting them

The recipe writes `config/routes/two_factor.py`; `setup(app, kernel)` serves it. Deleting the file
serves none.

```python
from collections.abc import Mapping

from fastapi import APIRouter, FastAPI
from xtr_http_kernel.routing.decorator import as_routes


@as_routes
def two_factor(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    # To leave a route out, filter the resource by name before including it:
    # sign_in = resources["two_factor"]
    # sign_in.routes = [r for r in sign_in.routes if r.name != "two_factor_email_resend"]
    app.include_router(resources["two_factor"])
    app.include_router(resources["two_factor_enrollment"])
```

| Resource | Route | Name | Feature |
|---|---|---|---|
| `two_factor` | `POST /2fa/email/resend` | `two_factor_email_resend` | `email` |
| `two_factor_enrollment` | `GET /account/two-factor/status` | `two_factor_enrollment_status` | `enrollment` |
| | `POST /account/two-factor/totp` | `two_factor_totp_begin` | and `totp` |
| | `POST /account/two-factor/totp/confirm` | `two_factor_totp_confirm` | and `totp` |
| | `POST /account/two-factor/totp/remove` | `two_factor_totp_remove` | and `totp` |
| | `POST /account/two-factor/backup-codes` | `two_factor_backup_codes_generate` | and `backup_codes` |
| | `POST /account/two-factor/email` | `two_factor_email_begin` | and `email` |
| | `POST /account/two-factor/email/confirm` | `two_factor_email_confirm` | and `email` |
| | `POST /account/two-factor/email/resend` | `two_factor_email_enrollment_resend` | and `email` |
| | `POST /account/two-factor/email/remove` | `two_factor_email_remove` | and `email` |

- Every route is always mounted; a feature off answers `404`.
- None is served at `/account/two-factor` itself: route your enrolment page there (the default
  `enrollment.page`), beside the routes, behind the same rule.
- Access rules: `^/2fa` `IS_AUTHENTICATED_2FA_IN_PROGRESS`, `^/account/two-factor`
  `IS_AUTHENTICATED_FULLY`.
- Turn enrolment on with `EnrollmentConfig(enabled=True)` and
  `recency_requires_second_factor=True` — the build refuses the first without the second.
- Move routes with `include_router(..., prefix=...)`, rename or filter them by `route.name`: the
  markers find each by its endpoint (`paths_by_endpoint`), so pages follow.

## Answers

| Request | Answer |
|---|---|
| JSON body or `Accept` preferring JSON | `200`/`201`/`202`: `{"status": "sent" \| "confirmed" \| "removed"}`, `{"provisioning_uri", "secret"}`, `{"codes": [...]}`, the status document |
| a refusal, in JSON | `{"error", "message", "retry_after"?}` — `403` `invalid_csrf_token` / `second_factor_required` / `reauthentication_required`, `409` `no_address` / `nothing_begun` / `not_enrolled`, `422` `invalid_code` / `invalid_address`, `429` `too_soon` / `too_many_attempts`, `503` `send_failed` |
| a form post | `303` to the code form (resend) or `enrollment.page` (enrolment), the outcome kept once in the session |

## Guards

- Forgery: a valid token in `_csrf_token` or `X-CSRF-Token` (ids: the code form's
  `csrf_token_id`; `enrollment.csrf_token_id`), or `Content-Type` exactly `application/json`. No
  token manager registered: JSON only. Never allow CORS with credentials on these paths.
- Resend: a pending sign-in asked for its `email` code now; user and realm from it, never from the
  body.
- Enrolment: a finished sign-in — one not finished is denied as the firewall answers any denial,
  never by the route: a remembered sign-in goes to the entry point, a pending one to its code
  form — on a firewall running the step (else `404`), recent per `is_authenticated_recently`, and
  holding a proof of a second factor where the user holds one. Confirmations count on the
  firewall's code throttling. `reauthentication_required` marks the session to re-authenticate
  (a trusted browser then skips nothing); `enrollment.enabled` beside
  `trusted_device.honored_on_re_authentication=True` is refused at build.
- The standing (`recent` / `second_factor_required` / `reauthentication_required`) is
  `TwoFactorChangeGuard`'s (`xtr_security_two_factor.enrollment`) — what
  `FactorChangeGuardInterface` (`xtr_security_http.authentication`) resolves to with the bundle
  active, so another package managing factors (passkeys) asks the same rule. A factor held in the
  realm asked about demands its proof even from a firewall without the step: manage passkeys and
  factors on a firewall where the step runs.
- The step's routes ask `FactorChangeGuardInterface` itself, so one guard governs every change.
  An application's own guard replaces it for all of them: from your bundle's `load_extension`,
  register a factory returning `FactorChangeGuardInterface` — a definition under the interface
  outranks the bundle's alias. A second bundle calling
  `services.alias(FactorChangeGuardInterface, ...)` is refused (`DuplicateServiceError`).
- Secrets: an app's secret in the JSON answer once, or on the page to a recent sign-in within
  `secret_display_lifetime`; backup codes kept for the page `result_lifetime` seconds, dropped
  unread once ended; `Cache-Control: no-store` on each. Keep sessions server-side.
- Addresses: a quoted mailbox or an address literal is refused (`422 invalid_address`).

## The pages

```python
from typing import Annotated

from xtr_security_two_factor import (
    EmailResendContext,
    EmailResendForm,
    TwoFactorEnrollmentContext,
    TwoFactorEnrollmentForm,
)


@app.get("/account/two-factor")  # enrollment.page, beside the step's routes
async def factors(
    page: Annotated[TwoFactorEnrollmentContext, TwoFactorEnrollmentForm()],
) -> dict[str, object]:
    return {
        "status": page.status.to_document(),
        "paths": dict(page.paths),  # route name -> path, None when not served
        "recent": page.recent,
        "outcome": page.outcome,
        "error": page.error,
        "backup_codes": list(page.backup_codes),  # shown once
        "token_id": page.csrf_token_id,
    }
```

The code page adds `resend: Annotated[EmailResendContext, EmailResendForm()]`: `path`,
`available_in`, `resent` (once), `send_failed` (until a code goes out), `recipient` (masked),
`csrf_token_id` — `path` is `None` unless the sign-in is asked for its emailed code now.

## Overriding

1. Move, rename or leave out routes in the routes file.
2. Replace a controller by defining its type as the application's own service.
3. Filter a route out and write your own over `EmailCodeResender`, `TotpEnrollment`,
   `BackupCodeManagerInterface`, `EmailEnrollment`.
4. Markup is yours: the two contexts above.
5. The email: `EmailConfig` templates, or `email.mailer`.
