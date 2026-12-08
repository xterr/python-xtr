# Flows: a sign-in in two steps

## The ordinary sign-in

1. The first factor (form login) succeeds. `AuthenticationTokenListener` asks the conditions, then
   the providers; a user with a factor gets a `TwoFactorToken` in place of the first factor's token.
2. `AuthenticationSuccessEventSuppressor` (255) stops the success event after the account check
   (256); `SuppressRememberMeListener` (-48) holds a remember-me cookie back.
3. The browser lands on any page: `TwoFactorAccessListener` (firewall step, -220) sends it to
   `auth_form_path`, keeping the page asked for. It lets through `PUBLIC_ACCESS` paths, paths whose
   rule is `IS_AUTHENTICATED_2FA_IN_PROGRESS`, the check and form paths and the logout.
4. `POST check_path`: `TwoFactorThrottlingListener` (2072) counts the code,
   `CheckBackupCodeListener` (64) spends a backup code, `CheckTwoFactorCodeListener` (48) proves an
   app's or an emailed code. The passport states `otp`.
5. The last provider proven hands back the first factor's token, marked
   `TwoFactorTokenAttributes.COMPLETE` once the whole login succeeded. The session id rotates,
   the remember-me cookie is set, a trust cookie is staged when asked, and
   `TwoFactorAuthenticationCompleteEvent` is announced. Proofs: `{"pwd": ..., "otp": ...}`.

## A sign-in by an emailed code

1. The first factor succeeds for a user with a confirmed address; the step holds the sign-in.
2. The code form is announced: the provider `email` is prepared before the page renders — a code
   is sent, unless one went out within `resend_interval` or a send limit is reached (nothing
   sent, the live code still works) — so the first display shows the wait and any failure. Once
   per sign-in: a transport refusing the email still counts as prepared (no retry on reload), and
   the form says `send_failed` until a code goes out — sent again by the form or in JSON —
   offering the other providers.
3. `POST /2fa/email/resend` (JSON, or the form with its token), for a sign-in asked for its
   emailed code now, sends a fresh code once the wait is over, ending the one before: `202`,
   `429` with `retry_after`, `503 send_failed`, `409 no_address`; a form is sent back `303` to
   the code form. A `503` in JSON tells the code form too, as a failed form resend does. Two
   asking at once send one email: the send slot is claimed before sending.
4. The code is posted to `check_path` as an app's is: checked against the live code's hash, spent
   once, the use written on the confirmed address alone.

## Managing factors through the step's routes

1. A finished sign-in reaches `/account/two-factor/...` (`IS_AUTHENTICATED_FULLY`).
2. Every action asks a recent sign-in and, where the user holds a factor, a proof of one: a
   sign-in that skipped its step gets `second_factor_required`; one past its window, or let past
   the step by a trusted browser, signs in again (`reauthentication_required`, or the entry point
   for a form, back to `enrollment.page`); either way the session is marked to re-authenticate,
   so the next login proves the second factor even on a trusted browser.
3. Confirming a sign-in's first app or address adds an `otp` proof dated at its latest proof
   (never later: recency is not stretched), so the session goes on to issue backup codes; it ends
   the trusted browsers (the factor generation changes) and, with codes by email, tells the
   confirmed address. Removing the last factor takes the backup codes too.

## A pending sign-in and the authorization endpoint

The step holds a pending sign-in back from `/authorize` whatever its rule; with the OpenID
Connect provider's prompt step (`openid_connect_server#prompt_listener`) on the same firewall:

| # | The end-user | The client asks | What happens | ID token |
|---|---|---|---|---|
| 1 | nobody | anything | login, password, code form, back to `/authorize` | `auth_time` = the code's moment; `amr` = `["mfa", "otp", "pwd"]` |
| 2 | pending | `prompt=none` | `login_required` sent to the client | none issued |
| 3a | pending, password within `max_age` | `max_age` | code form, back to `/authorize`, weighed again | as row 1 |
| 3b | pending, password older than `max_age` | `max_age` | pending token cleared; password, then code | as row 1 |
| 4 | pending | `prompt=login` | pending token cleared; password, then code | as row 1 |
| 5 | signed in | `prompt=login` | password, then code; a trusted browser is ignored | as row 1 |
| 6 | signed in long ago | `max_age` exceeded | password, then code; a trusted browser is ignored | only methods proven within `max_age` |
| 7 | remembered by a cookie | `max_age` | password, then code (a remembered sign-in proved nothing) | as row 1 |
| 8 | trusted browser | nothing special | password alone | `amr` = `["pwd"]`; token attribute `TwoFactorTokenAttributes.TRUSTED_DEVICE` |
| 9 | first factor stating `mfa` | anything | no step (`MultiFactorProofCondition`) | `amr` lists the first factor's methods and `mfa` |

- A code submitted for a step the prompt step cleared is refused, and `/authorize` still finds
  nobody signed in: an old step never stands in for the fresh sign-in.
- The prompt step marks the session with `RE_AUTHENTICATION_PROMPT_LOGIN` or
  `RE_AUTHENTICATION_MAX_AGE` (`xtr_security_openid_connect_server.prompt`).
  `TrustedDeviceCondition` weighs no trusted browser while it is there, unless
  `TrustedDeviceConfig(honored_on_re_authentication=True)`; then the code's proof is older than
  the demand, and `amr` drops it — the OpenID Connect provider states only the methods proven
  since a fresh sign-in was demanded, under `max_age` or `prompt=login` alike.
- A pending step whose password answered the mark puts it back (`ReAuthenticationListener`), and
  it then lasts until a code is proven on that session: an abandoned step leaves it, so the next
  login there weighs no trusted browser either — the safe side — and proves the code again.

## Recency

`TwoFactorConfig(recency_requires_second_factor=True)` makes `IS_AUTHENTICATED_RECENTLY` mean "a
recent second factor" for an enrolled user: a password typed again is not enough, and a sign-in a
trusted browser let through is recent only once a code is proven. The step's enrolment routes
demand it (`enrollment.enabled` without it is refused).

## JSON clients

`TwoFactorAuthenticatorConfig(json=True)`:

| Outcome | Answer |
|---|---|
| a code still owed | `401 {"error": "two_factor_required", "providers": [...]}` |
| a wrong code | `401 {"error": "two_factor_failed", "message": ...}` |
| finished | `200 {"two_factor_complete": true}` |

A provider sending something first sends it with `prepare_on_access_denied=True`, since a JSON
client is never shown a form. Name the firewall's `entry_point` beside a `JsonLoginConfig`.

```python
from xtr_security.bundle import FirewallConfig, JsonLoginConfig
from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig

FirewallConfig(
    pattern=r"^/api",
    stateless=False,
    provider="users",
    entry_point="api",
    authenticators=(
        JsonLoginConfig(check_path="/api/login"),
        TwoFactorAuthenticatorConfig(
            json=True, check_path="/api/2fa_check", auth_form_path="/api/2fa"
        ),
    ),
)
```
