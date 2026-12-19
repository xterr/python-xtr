/**
 * The passkey sign-in of the shop firewall, usernameless — the default a page should offer.
 *
 * Imported by the layout's entry only when the passkey button is used: the build writes it as
 * a chunk of its own, fetched then, so a page nobody signs in on never loads it. Its options
 * and check paths are the firewall's own; the ceremony is the browser's, through webauthn.ts.
 */
import { type Answer, post } from "./shared";
import { startAuthentication } from "./webauthn";

/** Ask the firewall for options, let the browser sign them, and send the answer back. */
export async function signIn(): Promise<Answer> {
  const options = await post("/login/passkey/options", {});
  const credential = await startAuthentication({ optionsJSON: options.body });
  return await post("/login/passkey/check", credential);
}
