#!/usr/bin/env node
// Per-session model picker between T3 Code and iii-acp.
// Interposes ACP JSON-RPC frames so each session's chosen ChatGPT model reaches harness_acp::run.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { createPicker } from "./iii-picker-state.mjs";

const ENGINE_URL = "ws://127.0.0.1:49134";
const PROVIDER = "openai-siwc";
const BRAIN_FN = "harness_acp::run";
const ACP_BIN = join(homedir(), ".local", "bin", "iii-acp");
const SDK_PACKAGE = join(homedir(), ".local", "share", "iii-chatgpt", "package.json");
const SETUP_METHODS = new Set(["session/new", "session/load", "session/resume"]);
const BRAIN_TIMEOUT_MS = 600000;
const BRAIN_TIMEOUT_MARGIN_MS = 15000;
const REFRESH_TIMEOUT_MS = 4000;
const LIST_TIMEOUT_MS = 2000;
const DISCOVERY_DEADLINE_MS = 6000;
const EOF_GRACE_MS = 5000;

// ACP owns stdout: frames only. Everything else goes to stderr.
console.log = (...args) => console.error(...args);
console.info = (...args) => console.error(...args);
console.debug = (...args) => console.error(...args);

const argv = process.argv.slice(2);
const brainFlag = argv.indexOf("--brain-fn");
if (brainFlag === -1 || brainFlag + 1 >= argv.length) {
  console.error("iii-picker: missing --brain-fn");
  process.exit(2);
}

const { registerWorker } = createRequire(SDK_PACKAGE)("iii-sdk");
const worker = registerWorker(ENGINE_URL, {
  workerName: `iii-picker-${process.pid}`,
  workerDescription: "Per-session ChatGPT model picker for iii-acp",
  invocationTimeoutMs: BRAIN_TIMEOUT_MS + BRAIN_TIMEOUT_MARGIN_MS,
});
const picker = createPicker();
const forwardFn = `iii_picker_${randomUUID().replace(/-/g, "")}::run`;

function brainTimeout(payload) {
  const requested = Number(payload && payload.timeout_ms);
  const base = Number.isFinite(requested) && requested > 0 ? requested : BRAIN_TIMEOUT_MS;
  return base + BRAIN_TIMEOUT_MARGIN_MS;
}

// Registered before the child is spawned so the first prompt already has a target.
worker.registerFunction(
  forwardFn,
  async (input) => {
    const payload = input && typeof input === "object" ? input : {};
    const chosen = picker.modelFor(payload.session_id);
    if (chosen === undefined) {
      return worker.call({ function_id: BRAIN_FN, payload, timeoutMs: brainTimeout(payload) });
    }
    return worker.call({
      function_id: BRAIN_FN,
      payload: { ...payload, model: chosen },
      timeoutMs: brainTimeout(payload),
    });
  },
  { description: "Routes one ACP turn to harness_acp::run with the session's chosen model" },
);

let catalogReady = false;
let catalogInFlight = null;

function discoverCatalog() {
  if (catalogReady) return Promise.resolve();
  if (!catalogInFlight) {
    catalogInFlight = (async () => {
      try {
        await worker.call({
          function_id: `provider::${PROVIDER}::refresh_models`,
          payload: {},
          timeoutMs: REFRESH_TIMEOUT_MS,
        });
      } catch {
        // Fall back to the models the router already holds.
      }
      try {
        const listed = await worker.call({
          function_id: "router::models::list",
          payload: { provider: PROVIDER },
          timeoutMs: LIST_TIMEOUT_MS,
        });
        picker.setCatalog(listed);
        catalogReady = true;
      } catch {
        // No catalog: keep stock default model behavior.
      }
    })().finally(() => {
      catalogInFlight = null;
    });
  }
  return catalogInFlight;
}

function awaitCatalog() {
  if (catalogReady) return Promise.resolve();
  let timer;
  return Promise.race([
    discoverCatalog(),
    new Promise((resolve) => {
      timer = setTimeout(resolve, DISCOVERY_DEADLINE_MS);
    }),
  ]).finally(() => clearTimeout(timer));
}

const childArgs = argv.slice();
childArgs[brainFlag + 1] = forwardFn;
const child = spawn(ACP_BIN, childArgs, { stdio: ["pipe", "pipe", "pipe"] });

let closing = false;
let emitChain = Promise.resolve();
const pendingSetup = new Set();

const frameKey = (id) => `${typeof id}:${id}`;
const isRequest = (frame) =>
  Boolean(frame) && typeof frame === "object" && typeof frame.method === "string" && frame.id !== undefined;
const isResponse = (frame) =>
  Boolean(frame) && typeof frame === "object" && frame.id !== undefined && typeof frame.method !== "string";
const writeFrame = (value) => {
  process.stdout.write(`${typeof value === "string" ? value : JSON.stringify(value)}\n`);
};
const writeChild = (line) => {
  if (closing || child.stdin.destroyed) return;
  child.stdin.write(`${line}\n`);
};

async function finish(code) {
  if (closing) return;
  closing = true;
  await emitChain.catch(() => {});
  try {
    await worker.shutdown();
  } catch {
    // Shutting down anyway.
  }
  await new Promise((resolve) => process.stdout.write("", resolve));
  process.exit(code);
}

function handleChildLine(line) {
  if (line.trim() === "") return Promise.resolve();
  let frame;
  try {
    frame = JSON.parse(line);
  } catch {
    writeFrame(line);
    return Promise.resolve();
  }
  const flushed = isResponse(frame) && pendingSetup.delete(frameKey(frame.id));
  const ready = flushed && frame.error === undefined ? awaitCatalog() : Promise.resolve();
  return ready.then(() => {
    try {
      frame = picker.response(frame) ?? frame;
    } catch {
      // Fall through with the child's frame unchanged.
    }
    writeFrame(frame);
  });
}

const parentLines = createInterface({ input: process.stdin, crlfDelay: Infinity });
parentLines.on("line", (line) => {
  if (line.trim() === "") return;
  let frame;
  try {
    frame = JSON.parse(line);
  } catch {
    writeChild(line);
    return;
  }
  if (isRequest(frame) && SETUP_METHODS.has(frame.method)) {
    pendingSetup.add(frameKey(frame.id));
    void discoverCatalog();
  }
  let local = null;
  try {
    local = picker.request(frame);
  } catch {
    local = null;
  }
  if (local) {
    writeFrame(local);
    return;
  }
  writeChild(line);
});
parentLines.on("close", () => {
  if (!child.stdin.destroyed) child.stdin.end();
  setTimeout(() => {
    if (!closing) child.kill("SIGTERM");
  }, EOF_GRACE_MS);
});

createInterface({ input: child.stdout, crlfDelay: Infinity }).on("line", (line) => {
  emitChain = emitChain.then(() => handleChildLine(line)).catch(() => {});
});

child.stderr.on("data", (chunk) => {
  if (!closing) process.stderr.write(chunk);
});
child.stdin.on("error", () => {});
child.on("error", (err) => {
  console.error(`iii-picker: iii-acp failed to start (${(err && err.code) || "error"})`);
  void finish(1);
});
child.on("close", (code) => {
  void finish(typeof code === "number" ? code : 1);
});

for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
  process.on(signal, () => {
    if (!closing) child.kill(signal);
    void finish(0);
  });
}
