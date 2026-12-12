# The passkey routes

## Mounting them

The recipe writes `config/routes/webauthn.py`; `setup(app, kernel)` serves it. Deleting the file
serves none.

```python
from collections.abc import Mapping

from fastapi import APIRouter, FastAPI
from xtr_http_kernel.routing.decorator import as_routes


@as_routes
def webauthn(app: FastAPI, resources: Mapping[str, APIRouter]) -> None:
    app.include_router(resources["webauthn_enrollment"])
```

| Route | Name | Body | Answer |
|---|---|---|---|
| `GET /account/passkeys/list` | `webauthn_passkey_list` | — | `{"passkeys": [...], "signal": {...} \| null}` |
| `POST /account/passkeys/options` | `webauthn_registration_options` | `{}` | the creation options |
| `POST /account/passkeys/register` | `webauthn_registration_result` | `{"credential", "label"?}` | `201 {"status": "registered", "passkey": {...}}` |
| `POST /account/passkeys/rename` | `webauthn_passkey_rename` | `{"credential_id", "label"}` | `{"status": "renamed"}` |
| `POST /account/passkeys/remove` | `webauthn_passkey_remove` | `{"credential_id"}` | `{"status": "removed", "last_passkey": bool}` |

- None at `/account/passkeys` itself: the application's page goes there, behind the same rule.
- Move with `include_router(..., prefix=...)` or filter by `route.name`; the page marker finds each
  route by its endpoint, a route left out is `None`.
- A passkey: `id`, `label`, `created_at`, `last_used_at`, `aaguid`, `provider_name` (only from an
  `AaguidNameProviderInterface`), `syncable`, `synced`, `transports`, `current`.
- Signal block: `rp_id`, `user_id`, `name`, `display_name`, `all_accepted_credential_ids`.

## Answers

`{"error", "message", "retry_after"?}`, `no-store`: `400 invalid_request`; `403`
`invalid_csrf_token` / `reauthentication_required` / `second_factor_required`; `404
credential_not_found` (another user's and unknown alike); `409` `registration_conflict` /
`credential_already_registered` / `last_sign_in_method`; `422` `invalid_credential` /
`invalid_label`; `429 too_many_requests` with `Retry-After`.

## Guard

1. The firewall serving the request runs passkeys, else `404`.
2. A finished sign-in — not pending, not remembered — else the firewall's denial.
3. `Content-Type` exactly `application/json`, else `403 invalid_csrf_token`.
4. `FactorChangeGuardInterface.standing(token, user, firewall_name, realm)`: two-factor's
   `TwoFactorChangeGuard` when active, else `RecencyFactorChangeGuard`. A factor held in the realm
   demands its proof even where no step runs.

The list asks 1 and 2 only. Registration options and results are bound to the user and firewall;
registration options count on the firewall's options limit.

## The last passkey

- `AlternativeSignInCheckerInterface.can_sign_in_without_passkeys(user, realm)` decides; the
  default `PasswordAlternativeSignInChecker` answers "has a non-empty password". Name your own in
  `WebauthnConfig.alternative_sign_in_checker`.
- Count and delete run under the xtr-lock key `webauthn:user:<handle>`: a shared lock store
  (Redis) on several workers.
- A removal ends every session the passkey signed in, at its next request; announces
  `FactorChangedEvent` (from `PasskeyInventory.remove`) then `CredentialRecordRemovedEvent`.

## Services for pages of your own

`PasskeyRegistration.begin(request, user, realm=..., creation_profile=..., firewall_name=...)` and
`.finish(request, user, credential, realm=..., firewall_name=..., label=...)`;
`PasskeyInventory.listing(realm, user, current=...)`, `.rename(...)`, `.remove(...)` — from
`xtr_security_webauthn.enrollment`. A controller type you register yourself replaces the bundle's.
