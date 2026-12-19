/**
 * The entry every page of the shop loads, from its layout: the stylesheet, and the passkey
 * sign-in button wherever a page has one.
 */
import "./main.css";
import { type Answer, show } from "./shared";
import { PasskeysUnsupportedError, passkeysSupported } from "./webauthn";

declare global {
  interface Window {
    signIn: () => Promise<Answer>;
  }
}

// The images the templates ask for by name with asset(): globbed here so the build writes
// them and its manifest names them, as nothing else imports them.
import.meta.glob("./images/*.svg", { eager: true, query: "?url", import: "default" });

// A dynamic import: the sign-in ceremony loads the first time it is used.
window.signIn = async () => (await import("./sign-in")).signIn();

const button = document.querySelector<HTMLButtonElement>("[data-passkey-sign-in]");
if (button !== null && !passkeysSupported()) {
  // Too old a browser: say so, and leave the password form as the way in.
  button.disabled = true;
  show(new PasskeysUnsupportedError().message);
}

button?.addEventListener("click", async (event) => {
  event.preventDefault();
  try {
    const answer = await window.signIn();
    if (answer.status === 200) {
      show(String(answer.body.status));
      window.location.assign(String(answer.body.target_path));
    } else {
      show(JSON.stringify(answer.body));
    }
  } catch (error) {
    if (error instanceof PasskeysUnsupportedError) show(error.message);
    // Cancelled, timed out, or no passkey for this site: the browser says which.
    else if (error instanceof DOMException) show(`No passkey sign-in: ${error.message}`);
    else throw error;
  }
});
