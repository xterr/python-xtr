# Ceremonies, proofs and decoys

## Profiles

`WebauthnConfig(creation_profiles={"default": CreationProfileConfig(...)}, request_profiles={...})`;
a firewall picks one by name (`creation_profile`, `request_profile`).

| `CreationProfileConfig` | Default |
|---|---|
| `challenge_length` | `32` (at least 16) |
| `timeout` | `300000` ms, 30000 to 600000 — also the pending options' lifetime |
| `resident_key` | `required` |
| `user_verification` | `preferred` |
| `attestation` | `none` — `direct` to earn `hwk` |
| `algorithms` | `(-8, -7, -257)`; RS1 (`-65535`) refused |
| `authenticator_attachment` | `None` |
| `hints` | `()` — `security-key`, `client-device`, `hybrid` |

`RequestProfileConfig` has `challenge_length`, `timeout`, `user_verification`, `hints`.

## Origins

- `allowed_origins` empty: `https://<rp_id>` (and `http://localhost[:port]` for `localhost`).
- Each origin's host is the RP id or, with `allow_subdomains=True`, below it; else refused.
- A cross-origin ceremony is refused unless `top_origin_validator` accepts its `topOrigin`; one
  saying `crossOrigin` without a `topOrigin` is refused.

## Proof methods

| Passkey | Proofs |
|---|---|
| backup eligible (may sync) | `swk` |
| device-bound, basic attestation chaining to a `trust_anchors` certificate (root or intermediate) | `hwk` |
| device-bound otherwise — `none`, self, `tpm`, `apple` | `pop` |
| always | `user` |
| user verified | `mfa` |

AAL (NIST SP 800-63B-4 App. B): a user-verified passkey is AAL2; `hwk` alone never AAL3;
presence-only without a second factor is AAL1. Token attributes (`WebauthnTokenAttributes`):
`webauthn_credential_id`, `webauthn_user_present`, `webauthn_user_verified`,
`webauthn_backup_eligible`, `webauthn_backup_state`; voters `IS_USER_PRESENT`, `IS_USER_VERIFIED`.

## Decoys

- A username-first answer for a username holding no passkey carries one to five decoys, stable per
  username, recognised from the id alone; lengths 16, 20, 32 or 64 bytes only.
- Every refusal of an id does the same work: one record lookup, one user-handle lookup, one
  signature check — counted in the tests, never timed.
- `fake_credentials_secret` is a string or a tuple — the first makes decoys, all recognise them.
  Rotate on exposure only; keep old secrets listed.
- More than five real passkeys stands out from decoys: accepted.

## Pending options

- Session (default): five per session at most; single use by binding — the record's usage count
  and last challenge, the unique credential id. A restored session can replay an older assertion
  within the `timeout`.
- `CacheOptionsStorageConfig()` (cache bundle): claimed under an xtr-lock key — atomic. Use on
  stateless firewalls and several workers, with shared stores.
- Options throttling: `OptionsThrottlingConfig(secret, limit=60, interval="1 minute")`, one count
  per IPv4 address or IPv6 /64, for sign-in and registration options alike.
