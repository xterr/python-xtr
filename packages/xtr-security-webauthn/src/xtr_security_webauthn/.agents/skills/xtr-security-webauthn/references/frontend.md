# The page's script

## Signing in, with the browser's own API

The routes answer options as WebAuthn's JSON and read the credential as `toJSON()` writes it, so
the browser's own WebAuthn Level 3 calls are the whole client: no library, no script from another
origin, `script-src 'self'`. They are in Chrome and Edge 129, Firefox 119 and Safari 18.4.

```javascript
class PasskeysUnsupportedError extends Error {}

const supported = () =>
  typeof globalThis.PublicKeyCredential?.parseCreationOptionsFromJSON === "function" &&
  typeof globalThis.PublicKeyCredential?.parseRequestOptionsFromJSON === "function";

let pending; // one ceremony at a time: a new one aborts the one still waiting
function nextCeremony() {
  pending?.abort();
  pending = new AbortController();
  return pending.signal;
}

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return response.json();
}

async function signIn() {
  if (!supported()) throw new PasskeysUnsupportedError();
  const publicKey = PublicKeyCredential.parseRequestOptionsFromJSON(
    await post("/login/passkey/options", {}),
  );
  const credential = await navigator.credentials.get({ publicKey, signal: nextCeremony() });
  return post("/login/passkey/check", toJSON(credential));
}

async function addPasskey(label) {
  if (!supported()) throw new PasskeysUnsupportedError();
  const publicKey = PublicKeyCredential.parseCreationOptionsFromJSON(
    await post("/account/passkeys/options", {}),
  );
  const credential = await navigator.credentials.create({ publicKey, signal: nextCeremony() });
  return post("/account/passkeys/register", { credential: toJSON(credential), label });
}
```

- Every request is `Content-Type: application/json` — the routes' proof the page sent it.
- Where `supported()` is false, say so ("This browser cannot use passkeys; sign in with your
  password") and keep the password form: never send such a browser a ceremony it cannot run.
- Conditional mediation: `autocomplete="username webauthn"` on the username field and, on load,
  `navigator.credentials.get({ publicKey, mediation: "conditional", signal })` once
  `PublicKeyCredential.isConditionalMediationAvailable()` resolves true; it asks for options on
  every page load, which the options limit (60 a minute per client) allows for.
- Answers: `200 {"status": "signed_in", "target_path"}`; `401 {"error": "Invalid credentials."}`;
  `401 {"error": "unknown_credential", "credential_id"}`; `429 {"error": "too_many_requests"}`.
  `target_path` is the page kept for the return trip when it is on the request's own origin, or
  else the firewall's `default_target_path` — which may be another origin's URL: navigate to it
  with `location.assign(target_path)`.

### When `toJSON()` is missing

Some password-manager extensions wrap `navigator.credentials` and hand back a credential without
`toJSON()`. Write the same members by hand — base64url, unpadded — as the routes read them:

```javascript
const base64url = (bytes) =>
  btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/, "");

function toJSON(credential) {
  if (typeof credential.toJSON === "function") return credential.toJSON();
  const { response } = credential;
  const written = { clientDataJSON: base64url(response.clientDataJSON) };
  if ("attestationObject" in response) {
    written.attestationObject = base64url(response.attestationObject);
    written.transports = response.getTransports?.() ?? [];
    written.publicKeyAlgorithm = response.getPublicKeyAlgorithm?.();
  } else {
    written.authenticatorData = base64url(response.authenticatorData);
    written.signature = base64url(response.signature);
    written.userHandle = response.userHandle ? base64url(response.userHandle) : null;
  }
  return {
    id: credential.id,
    rawId: base64url(credential.rawId),
    type: credential.type,
    response: written,
    authenticatorAttachment: credential.authenticatorAttachment,
    clientExtensionResults: credential.getClientExtensionResults?.() ?? {},
  };
}
```

The routes need `id` equal to `rawId`, `type` `public-key`, and in `response` either
`clientDataJSON` and `attestationObject` (a registration; `transports` and `publicKeyAlgorithm`
optional) or `clientDataJSON`, `authenticatorData` and `signature` (a sign-in; `userHandle`
optional, `""` read as none). Extension results holding bytes are not encoded by this fallback.

### Older browsers

An application that must serve browsers older than the floor above uses
[`@simplewebauthn/browser`](https://simplewebauthn.dev/docs/packages/browser) instead —
`startRegistration({ optionsJSON })` and `startAuthentication({ optionsJSON })` take and give the
same JSON. Install it, pin its version and bundle it with the application's build; never load it
from a CDN, which would put another origin's code in `script-src` and in every sign-in.

## Signal API

```javascript
async function forgetUnknown(answer, rpId) {
  if (answer.error === "unknown_credential" && PublicKeyCredential.signalUnknownCredential) {
    await PublicKeyCredential.signalUnknownCredential({ rpId, credentialId: answer.credential_id });
  }
}

async function signalAccepted(signal) {
  if (PublicKeyCredential.signalAllAcceptedCredentials) {
    await PublicKeyCredential.signalAllAcceptedCredentials({
      rpId: signal.rp_id,
      userId: signal.user_id,
      allAcceptedCredentialIds: signal.all_accepted_credential_ids,
    });
  }
}

async function signalDetails(signal) {
  if (PublicKeyCredential.signalCurrentUserDetails) {
    await PublicKeyCredential.signalCurrentUserDetails({
      rpId: signal.rp_id,
      userId: signal.user_id,
      name: signal.name,
      displayName: signal.display_name,
    });
  }
}
```

- Each call is there only in the browsers that have the Signal API; where one is missing, send
  nothing.
- `unknown_credential` comes only in a usernameless sign-in, for an id the store lacks that is no
  decoy; `signal_unknown_credentials=False` turns it off.
- `signal` (from the list or `PasskeyManagementContext.signal`) after a removal, and after the
  user's name changes. Before `webauthn:disable`, signal an empty accepted list where the user can
  still reach a page.
- One credential store per RP id: two would make browsers drop each other's passkeys.
- A user class implementing `WebauthnDisplayNameInterface` names itself to the browser; one
  implementing `WebauthnNameInterface` (`get_webauthn_name()`) sets the username line the passkey
  picker shows. Blank or absent, the identifier is shown.
- Never CORS with credentials on these paths.
