/**
 * WebAuthn through the browser's own API: no library, and no script from anywhere else.
 *
 * The routes answer options as WebAuthn's JSON and read the credential as `toJSON()` writes
 * it: `PublicKeyCredential.parseCreationOptionsFromJSON` / `parseRequestOptionsFromJSON` turn
 * the one into what `navigator.credentials` takes, the credential's `toJSON()` gives the other.
 * That is WebAuthn Level 3 — Chrome and Edge 129, Firefox 119, Safari 18.4; an older browser
 * gets a PasskeysUnsupportedError, and the page offers the password instead.
 */

type Json = Record<string, unknown>;

/** The browser has no WebAuthn, or not the Level 3 JSON calls this module relies on. */
export class PasskeysUnsupportedError extends Error {
  override name = "PasskeysUnsupportedError";
  override message = "This browser cannot use passkeys; sign in with your password.";
}

/** Whether this browser has the WebAuthn Level 3 calls this module relies on. */
export const passkeysSupported = (): boolean =>
  (["parseCreationOptionsFromJSON", "parseRequestOptionsFromJSON"] as const).every(
    (call) => typeof globalThis.PublicKeyCredential?.[call] === "function",
  );

let pending: AbortController | undefined;

/** One ceremony at a time: starting one aborts any still waiting on the authenticator. */
function nextCeremony(): AbortSignal {
  pending?.abort(new DOMException("Another passkey ceremony started.", "AbortError"));
  pending = new AbortController();
  return pending.signal;
}

/** Register a passkey with the options the registration route answered. */
export async function startRegistration({ optionsJSON }: { optionsJSON: Json }): Promise<Json> {
  if (!passkeysSupported()) throw new PasskeysUnsupportedError();
  const publicKey = PublicKeyCredential.parseCreationOptionsFromJSON(optionsJSON as never);
  return toJSON(await navigator.credentials.create({ publicKey, signal: nextCeremony() }));
}

/** Sign in with a passkey, with the options the firewall's options path answered. */
export async function startAuthentication({ optionsJSON }: { optionsJSON: Json }): Promise<Json> {
  if (!passkeysSupported()) throw new PasskeysUnsupportedError();
  const publicKey = PublicKeyCredential.parseRequestOptionsFromJSON(optionsJSON as never);
  return toJSON(await navigator.credentials.get({ publicKey, signal: nextCeremony() }));
}

const base64url = (bytes: ArrayBuffer): string =>
  btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replace(/=+$/, "");

/** The credential's own `toJSON()` — or, where a password manager's wrapper around
 * `navigator.credentials` dropped it, the same members, written as the routes read them. */
function toJSON(found: Credential | null): Json {
  const credential = found as PublicKeyCredential;
  if (typeof credential.toJSON === "function") return credential.toJSON() as Json;
  const response = credential.response as AuthenticatorAttestationResponse &
    AuthenticatorAssertionResponse;
  const written: Json = { clientDataJSON: base64url(response.clientDataJSON) };
  if ("attestationObject" in response) {
    written.attestationObject = base64url(response.attestationObject);
    written.transports = response.getTransports?.() ?? [];
    written.publicKeyAlgorithm = response.getPublicKeyAlgorithm?.();
  } else {
    written.authenticatorData = base64url(response.authenticatorData);
    written.signature = base64url(response.signature);
    written.userHandle = response.userHandle ? base64url(response.userHandle) : null;
  }
  const { id, rawId, type, authenticatorAttachment } = credential;
  const clientExtensionResults = credential.getClientExtensionResults?.() ?? {};
  const shared = { id, rawId: base64url(rawId), type, authenticatorAttachment };
  return { ...shared, response: written, clientExtensionResults };
}

/** What the shop tells the browser — `PublicKeyCredential.signal<Name>(options)` — so it
 * offers only the passkeys still accepted, under the user's current name. */
export type Signal = { rpId: string } & (
  | { signalName: "UnknownCredential"; credentialId: string }
  | { signalName: "AllAcceptedCredentials"; userId: string; allAcceptedCredentialIds: string[] }
  | { signalName: "CurrentUserDetails"; userId: string; name: string; displayName: string }
);

/** Send a signal through the browser's Signal API; one without that call is sent nothing. */
export async function sendSignal({ signalName, ...options }: Signal): Promise<void> {
  const signals = globalThis.PublicKeyCredential as unknown as Record<string, unknown> | undefined;
  const call = signals?.[`signal${signalName}`];
  if (typeof call === "function") await call.call(signals, options);
}
