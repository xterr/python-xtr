/**
 * The passkey management page's own entry: add, list and remove a passkey, and tell the
 * browser which credentials the shop still accepts, under the user's current name.
 *
 * The page hands over where each route is mounted and what the browser's signal calls take,
 * in two JSON blocks it renders: data, not code, so the content security policy has nothing
 * to allow there.
 */
import { type Answer, post, show } from "./shared";
import {
  PasskeysUnsupportedError,
  passkeysSupported,
  sendSignal,
  startRegistration,
} from "./webauthn";

/** Where the passkey routes are mounted, found by the endpoint each calls. */
interface Paths {
  readonly webauthn_registration_options: string;
  readonly webauthn_registration_result: string;
  readonly webauthn_passkey_list: string;
  readonly webauthn_passkey_remove: string;
}

/** What the browser's signal calls take: the relying party, the user, the credentials kept. */
interface Signal {
  readonly rp_id: string;
  readonly user_id: string;
  readonly name: string;
  readonly display_name: string;
  readonly all_accepted_credential_ids: string[];
}

/** The account page's calls, for a person — or a test driving the browser — to make. */
interface PasskeyManagement {
  paths: Paths;
  addPasskey: (label: string) => Promise<Answer>;
  listPasskeys: () => Promise<unknown>;
  removePasskey: (id: string) => Promise<Answer>;
  tell: () => Promise<void>;
}

declare global {
  interface Window extends PasskeyManagement {}
}

function read<T>(id: string): T {
  return JSON.parse(document.getElementById(id)?.textContent ?? "{}") as T;
}

const paths = read<Paths>("paths");
const signal = read<Signal>("signal");

const management: PasskeyManagement = {
  paths,
  async addPasskey(label) {
    const options = await post(paths.webauthn_registration_options, {});
    const credential = await startRegistration({ optionsJSON: options.body });
    return await post(paths.webauthn_registration_result, { credential, label });
  },
  async listPasskeys() {
    return (await fetch(paths.webauthn_passkey_list)).json();
  },
  async removePasskey(id) {
    const answer = await post(paths.webauthn_passkey_remove, { credential_id: id });
    if (answer.status === 200) {
      // Tell the browser the credential went, so it offers it no more.
      await sendSignal({ signalName: "UnknownCredential", rpId: signal.rp_id, credentialId: id });
    }
    return answer;
  },
  async tell() {
    // Every credential still accepted, so a browser drops the ones removed — and the name
    // the user goes by now, so it shows that one beside them.
    const user = { rpId: signal.rp_id, userId: signal.user_id };
    await sendSignal({
      signalName: "AllAcceptedCredentials",
      ...user,
      allAcceptedCredentialIds: signal.all_accepted_credential_ids,
    });
    await sendSignal({
      signalName: "CurrentUserDetails",
      ...user,
      name: signal.name,
      displayName: signal.display_name,
    });
  },
};

Object.assign(window, management);

if (!passkeysSupported()) {
  // Too old a browser to add a passkey: the password stays the way in.
  show(new PasskeysUnsupportedError().message);
}
