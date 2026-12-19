/**
 * The entry every page of the shop loads, from its layout: the stylesheet, and the passkey
 * sign-in button wherever a page has one.
 */
import "./main.css";
import { type Answer, show } from "./shared";

declare global {
  interface Window {
    signIn: () => Promise<Answer>;
  }
}

// The images the templates ask for by name with asset(): globbed here so the build writes
// them and its manifest names them, as nothing else imports them.
import.meta.glob("./images/*.svg", { eager: true, query: "?url", import: "default" });

// A dynamic import: the sign-in code, and the WebAuthn library with it, load on first use.
window.signIn = async () => (await import("./sign-in")).signIn();

document.querySelector("[data-passkey-sign-in]")?.addEventListener("click", async (event) => {
  event.preventDefault();
  const answer = await window.signIn();
  if (answer.status === 200) {
    show(String(answer.body.status));
    window.location.assign(String(answer.body.target_path));
  } else {
    show(JSON.stringify(answer.body));
  }
});
