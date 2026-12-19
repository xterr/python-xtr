// The shop's frontend build. The application never runs it: it reads the manifest this
// writes, and hands out the files beside it. Rebuild from this directory with
// `bunx --bun vite build`, and commit what it wrote under ../public/build.
//
// A plain object, not `defineConfig(...)`: run through bunx, no `vite` package is
// installed beside this file to import it from.
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

// Writes the subresource integrity hash of each file a manifest entry names — every built
// script, and a stylesheet entry were there one — into the manifest, where the application
// reads it: the script and preload tags then carry `integrity`, and a browser refuses a file
// that is not what this build wrote.
const manifestIntegrity = {
  name: "bookshop:manifest-integrity",
  apply: "build",
  writeBundle({ dir }) {
    const path = join(dir, ".vite", "manifest.json");
    const manifest = JSON.parse(readFileSync(path, "utf8"));
    for (const entry of Object.values(manifest)) {
      if (/\.(?:js|css)$/.test(entry.file)) {
        const digest = createHash("sha384")
          .update(readFileSync(join(dir, entry.file)))
          .digest("base64");
        entry.integrity = `sha384-${digest}`;
      }
    }
    writeFileSync(path, `${JSON.stringify(manifest, null, 2)}\n`);
  },
};

export default {
  // The url_prefix of the "app" asset package: where the application hands these files out,
  // and where the dev server serves the entries under while developing.
  base: "/build/",
  plugins: [manifestIntegrity],
  server: { port: 5173, strictPort: true, origin: "http://localhost:5173" },
  build: {
    // .vite/manifest.json: what the application looks each entry and asset up in.
    manifest: true,
    // Every file a stylesheet or a script refers to stays a file, named in the manifest.
    assetsInlineLimit: 0,
    outDir: "../public/build",
    emptyOutDir: true,
    rollupOptions: {
      // Two entries: the layout's, on every page, and the passkey management page's own.
      input: ["src/main.ts", "src/account.ts"],
    },
  },
};
