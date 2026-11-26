#!/usr/bin/env bun
/**
 * Counterparts behind a line-JSON bridge, for the adebench adapter (adebench/counterparts.py).
 *
 * Opens the published npm package's own MCP server in process (openServer, the composition its stdio
 * entry point uses, with the package's local static embedder), bound to one session, and forwards each
 * request to McpServer.call(tool, args): the same tool code Claude Code reaches over stdio. It answers
 * with the tool's result as it is (content text + structuredContent), nothing re-rendered.
 *
 *   COUNTERPARTS_REQUIRE_EXPLICIT_DIR=1 bun counterparts_bridge.ts <package root> <data dir> <session id> <scope>
 *   stdin:  {"id": 1, "tool": "recall", "args": {...}}        one per line
 *           {"id": 2, "op": "tools_list"}                     the size of the tools/list this server declares
 *   stdout: {"id": 1, "ok": true, "text": "...", "structured": {...}, "isError": false, "ms": 12.3}
 *
 * <scope> is the project path the session belongs to, a label only (recall prints it in each item's
 * "learned ... in" line), so a neutral one keeps local paths out of the door text. The package's source
 * runs under bun as published (TypeScript, no build step).
 */
import { mkdirSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve, sep } from "node:path";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";

const [pkg, dirArg, session, scopeArg] = process.argv.slice(2);
if (!pkg || !dirArg || !session || !scopeArg) throw new Error("usage: counterparts_bridge.ts <package root> <data dir> <session> <scope>");
const dir = resolve(dirArg);
// never a user's own memory: the default store lives under the home folder
for (const live of [".counterparts"].map((d) => resolve(homedir(), d))) {
  if (dir === live || dir.startsWith(live + sep)) throw new Error(`refusing a user's own store: ${dir}`);
}
mkdirSync(dir, { recursive: true });

const { openServer } = await import(pathToFileURL(join(pkg, "src/adapters/mcp/index.ts")).href);
const { openStaticEmbedder } = await import(pathToFileURL(join(pkg, "src/adapters/claude-code/embed-client.ts")).href);
const { toolDefinitions } = await import(pathToFileURL(join(pkg, "src/adapters/mcp/tools.ts")).href);

// the weights (npm `counterparts-model-potion`, the package's one dependency) are found the way the
// package finds them, from its own module
const events: string[] = [];
const embedder = openStaticEmbedder({ onEvent: (n: string) => events.push(n) });
if (events.includes("embed.refused")) throw new Error(`static embedder refused: ${events.join(", ")}`);
const server = openServer({
  dir,
  session,
  scope: scopeArg,
  embedder,
  registryDir: dir,
  scopesFile: join(dir, "..", "scopes.json"),
  // fixed, so a run reads the same wherever it runs (the set's dates are days, not times)
  timeZone: "UTC",
});

const out = (o: unknown) => process.stdout.write(JSON.stringify(o) + "\n");
out({ ready: true, embedder: events });
const rl = createInterface({ input: process.stdin });
for await (const line of rl) {
  if (!line.trim()) continue;
  let req: { id: unknown; tool: string; op?: string; args?: Record<string, unknown> };
  try {
    req = JSON.parse(line);
  } catch (e) {
    out({ id: null, ok: false, error: `bad json: ${(e as Error).message}` });
    continue;
  }
  const t0 = performance.now();
  if (req.op === "tools_list") {
    out({ id: req.id, ok: true, bytes: Buffer.byteLength(JSON.stringify(toolDefinitions(false)), "utf8"), ms: performance.now() - t0 });
    continue;
  }
  try {
    const r = await server.call(req.tool, req.args ?? {});
    const text = (r.content ?? []).map((c: { text?: string }) => c.text ?? "").join("");
    out({ id: req.id, ok: true, text, structured: r.structuredContent ?? null, isError: r.isError === true, ms: performance.now() - t0 });
  } catch (e) {
    out({ id: req.id, ok: false, error: `${(e as Error).name}: ${(e as Error).message}`, ms: performance.now() - t0 });
  }
}
