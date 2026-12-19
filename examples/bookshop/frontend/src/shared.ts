/**
 * What every script of the shop shares: posting JSON to a route, and showing its answer.
 *
 * Imported by the layout's entry, the passkey management page's entry and the sign-in chunk,
 * so the build keeps it in a chunk of its own, preloaded once by whichever entry comes first.
 */

/** What a route answered: its status, and the JSON body it sent. */
export interface Answer {
  readonly status: number;
  readonly body: Readonly<Record<string, unknown>>;
}

/**
 * Post `body` as JSON. Every passkey route takes exactly `application/json`: that content
 * type is its proof that the shop's own page sent the request.
 */
export async function post(path: string, body: unknown): Promise<Answer> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return { status: response.status, body: await response.json() };
}

/** Write `text` where the page shows a route's answer. */
export function show(text: string): void {
  const answer = document.getElementById("answer");
  if (answer !== null) {
    answer.textContent = text;
  }
}
