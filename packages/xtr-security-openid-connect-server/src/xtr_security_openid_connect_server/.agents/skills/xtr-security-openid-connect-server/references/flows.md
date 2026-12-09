# Flows

What a sign-in does end to end, and what each request parameter changes.

## The authorization code flow, with `openid`

1. The client sends the browser to `authorize_path` with `response_type=code`, `client_id`,
   `redirect_uri`, `scope` containing `openid`, and usually `state`, `nonce`, `code_challenge` and
   `code_challenge_method`. `GET` and a form-encoded `POST` both work.
2. The login firewall's chain runs. The prompt step acts there when the request carries `prompt` or
   `max_age`, and nothing else does.
3. `OpenIdAuthCodeGrant.validate_authorization_request` reads the shipped request first — an
   unknown client or an unregistered redirect is refused as it always was — then `nonce`, `prompt`
   and `max_age`. A request asking for `openid` and naming no `redirect_uri` is `invalid_request`,
   answered as a document, because it named nowhere to send a refusal.
4. `OAuth2Events.AUTHORIZATION_REQUEST_RESOLVE` is dispatched. `stamp_auth_time` records the
   sign-in time and the methods it was made with at priority `2048`; the application's consent
   listener, below it, approves, denies or answers a page.
5. The code is minted with the `nonce`, the sign-in time and its methods sealed into it beside
   what the shipped flow seals, and the browser goes back to the redirect URI.
6. The client redeems the code at `/token`. The shipped half runs first, so an unreadable, expired,
   spent or another client's code is refused in the protocol's own words. Then the sign-in is read
   back out of the code and handed to the answer.
7. The answer is the bearer answer plus `id_token`, signed with the authorization server's key and
   `kid`.

## What the ID token carries

| Claim | From |
|---|---|
| `iss` | `authorization_server.issuer` |
| `sub` | The resource owner's identifier, as the code named it |
| `aud` | The client's identifier, as a string |
| `iat` | The clock, when the answer is built |
| `exp` | `iat + id_token_ttl`, or the access token's own expiry when that setting is unset |
| `auth_time` | The newest authentication proof on the firewall's token at the authorization endpoint, when an end-user is signed in — on the way back from a sign-in the client demanded, the newest made since the demand. Omitted when unknown, and for a sign-in still in progress |
| `amr` | The methods the signed-in end-user proved, as RFC 8176 names them, sorted: every one on the firewall's token but the unspecified `*`; with a `max_age`, only those proven within it; on the way back from a sign-in the client demanded, only those proven since the demand; and `mfa` beside them when they prove factors of two kinds, or one already states it. Omitted when there are none, and for a sign-in still in progress |
| `nonce` | The `nonce` the authorization request carried. Omitted when it carried none |
| `at_hash` | The left half of the digest of the access token string answered beside it, base64url without padding, under the digest the `alg` signs with — for `EdDSA`, the one its key's curve signs with: SHA-512 over Ed25519, 114 octets of SHAKE256 over Ed448 |

Nothing else. `name`, `email`, `address` and `phone_number` are `/userinfo`'s, never the ID token's.

The kinds of factor `mfa` counts: knowledge — `pwd`, `pin`, `kba`; possession — `otp`, `hwk`,
`swk`, `pop`, `sms`, `tel`, `sc`; inherence — `fpt`, `face`, `iris`, `retina`, `vbm`. Two
methods of one kind are one factor proven twice; a method of none of them (`geo`, `user`, `rba`,
…) counts for nothing. A method proven at an earlier sign-in and carried over to this one's token
is stated only while no `max_age` excludes it and no fresh sign-in was demanded since, so a client
asking for a fresh sign-in — `prompt=login`, `max_age=0`, or a `max_age` exceeded — reads only
what that sign-in proved.

An ID token is answered only when the grant handed the answer an identity **and** the granted
scopes contain `openid`. The refresh grant hands none, so a refresh answer never carries one.

## `prompt`

Read as a space-separated set. A value this server does not act on, and `none` beside any other
value, are `invalid_request` — refused rather than ignored, so a client never carries on believing
it was honoured. `select_account` is therefore refused too.

Where the end-user stands is read off the login firewall's token through the application's
`AuthenticationTrustResolverInterface`, and nothing else:

- **signed in** — `is_full_fledged(token)` or `is_remember_me(token)`;
- **a sign-in in progress** — `is_authenticated(token)` and neither of those: a sign-in with a step
  still to take, a second factor after the password, which the package adding the step tells the
  resolver about;
- **nobody** — anything else.

| Value | Nobody signed in | Sign-in in progress | Signed in |
|---|---|---|---|
| (none) | The endpoint's own `access_denied`, or whatever the login firewall does | The steps after the prompt step finish it, then the flow goes on | The flow goes on |
| `none` | `login_required` at the validated redirect URI, with `state` echoed back | `login_required`, the same — nobody is signed in until the last step is taken | The flow goes on; the consent listener raises `consent_required(event)` if consent is still needed |
| `login` | Redirect to `login_path`, marked `RE_AUTHENTICATION_PROMPT_LOGIN` | Abandoned — cleared from the token storage — then the same redirect | Redirect to `login_path`, marked — they sign in again |
| `consent` | Redirect to `login_path`; then the consent listener's | As with no `prompt` | The consent listener shows its page |

## `max_age`

A whole number of seconds, zero or more; anything else is `invalid_request`.

The sign-in's age is the newest authentication proof on the firewall's token, measured against the
injected clock. A token that proves nothing — a remembered login — has no known sign-in time, so it
is never fresh enough for any `max_age`. A sign-in in progress is measured the same way, by the
proof it holds so far.

`max_age=0` asks what `prompt=login` asks (OpenID Connect Core errata): no sign-in is fresh enough
for it, `prompt=none` beside it is `login_required`, and the request parked for the return trip
leaves it out, as it leaves `login` out of `prompt`.

| State | Outcome |
|---|---|
| Fresh enough | The flow goes on; the ID token states `auth_time` |
| Too old, or unknown | A re-login: redirect to `login_path`, the request parked, marked `RE_AUTHENTICATION_MAX_AGE` |
| Too old with `prompt=none` | `login_required` — no page may be shown |
| A sign-in in progress, fresh enough | The steps after the prompt step finish it; back at the endpoint its age is decided again |
| A sign-in in progress, too old | Abandoned — cleared from the token storage — then the same re-login |
| Nobody signed in | Redirect to `login_path`, not marked: a first sign-in is fresh whatever the `max_age` |

## The re-login round trip

`prompt=login`, or an exceeded `max_age`, parks the authorization request in the login firewall's
session, marks the re-authentication there, and answers a `302` to `login_path`:

1. The request kept is the original one with `login` taken out of `prompt`, and `prompt` dropped
   when nothing is left in it — so the return trip goes on to the code instead of asking again. A
   request that arrived as a posted form is kept as the `GET` the return trip makes.
2. The session's `SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE` holds
   `RE_AUTHENTICATION_PROMPT_LOGIN` (`"oidc_prompt_login"`) or `RE_AUTHENTICATION_MAX_AGE`
   (`"oidc_max_age"`), both from `xtr_security_openid_connect_server.prompt`. The login page reads
   it with `AuthenticationUtils(request).get_re_authentication_attribute()`; whatever runs during
   the login reads it the same way — still there when the token is created — to know a fresh
   sign-in was demanded, so nothing remembered, a device trusted earlier say, stands in for a step.
   The form login removes it once it succeeds.
3. A sign-in still in progress is cleared from the token storage first: finished, it would let a
   proof older than the request stand in for the fresh sign-in.
4. The end-user signs in on the login page. The firewall sends them back to the parked path.
5. The chain runs again. `prompt` no longer asks for a re-login, the sign-in is new, and the flow
   goes on. The session also kept when the fresh sign-in was demanded, beside the parked path: the
   prompt step recognises the parked request — and a consent form posting it back — by its path and
   parameters, and records that moment on the request's `ReAuthenticationDemand`, so
   `stamp_auth_time` reads only the proofs made since. A method proven at an earlier sign-in and
   carried over to the new token is left out of `amr`, and does not make it `mfa`.
6. Reaching the parked request without having signed in since — no proof on the token made after
   the demand — sends the end-user to `login_path` again, the session marked as before: the sign-in
   demanded is still owed. Proofs are whole seconds, so a proof made the second the demand was made
   counts for none: only one made after it is a sign-in since.
7. The demand ends once honoured: kept, marked so, for a consent form posting the parked request
   back — which carries it too — and forgotten when that form arrives, or when the parked request is
   made again instead, which is then a plain request.

The firewall must keep a session for step 1. A stateless one raises `InvalidConfigurationError`
naming `stateless`, the firewall and `login_firewall`.

## `/userinfo`

| Request | Answer |
|---|---|
| `GET` or form `POST` with a bearer token granted `openid`, naming an end-user | `200`, `application/json`, `cache-control: no-store`, `{"sub": …, **claims}` |
| No token, or a token this server did not issue | `401` `invalid_token`, with a `Bearer` challenge |
| A client-credentials token, whose caller names no end-user | `401` `invalid_token` |
| A token not granted `openid` | `403` `insufficient_scope` |
| A `POST` whose `Content-Type` is not `application/x-www-form-urlencoded`, or that names none — even with no body | `400` `invalid_request` |

`sub` is answered first and is the identifier the ID token named, so a client can compare them; no
claim of the identity provider's replaces it, not even one called `sub`. The token is read from the
`Authorization` header only — a token in the form body alone is not read.
