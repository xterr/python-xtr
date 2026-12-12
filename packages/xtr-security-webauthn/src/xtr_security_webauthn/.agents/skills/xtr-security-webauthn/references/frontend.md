# The page's script

## Signing in

```javascript
import { startAuthentication, startRegistration } from "@simplewebauthn/browser";

async function post(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return response.json();
}

async function signIn() {
  const optionsJSON = await post("/login/passkey/options", {});
  const credential = await startAuthentication({ optionsJSON });
  return post("/login/passkey/check", credential);
}

async function addPasskey(label) {
  const optionsJSON = await post("/account/passkeys/options", {});
  const credential = await startRegistration({ optionsJSON });
  return post("/account/passkeys/register", { credential, label });
}
```

- Every request is `Content-Type: application/json` — the routes' proof the page sent it.
- Conditional mediation: `autocomplete="username webauthn"` on the username field and
  `startAuthentication({ optionsJSON, useBrowserAutofill: true })` on load; it asks for options on
  every page load, which the options limit (60 a minute per client) allows for.
- Answers: `200 {"status": "signed_in", "target_path"}`; `401 {"error": "Invalid credentials."}`;
  `401 {"error": "unknown_credential", "credential_id"}`; `429 {"error": "too_many_requests"}`.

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
