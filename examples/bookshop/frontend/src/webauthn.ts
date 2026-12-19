/**
 * The browser side of WebAuthn: @simplewebauthn/browser, imported from a CDN as an ES module.
 *
 * The build leaves this URL as it is, so the shop installs no npm package; the content
 * security policy lets scripts load from that one origin. The library names its Signal API
 * one call, `sendSignal`, since v14.
 */
export {
  sendSignal,
  startAuthentication,
  startRegistration,
} from "https://esm.sh/@simplewebauthn/browser@14";
