#!/usr/bin/env node
// Pure, synchronous per-process session state for the iii ACP model picker.
// Catalog + per-session model selections; no I/O, no timers, no promises.
import { pathToFileURL } from "node:url";

const PROVIDER = "openai-siwc";
const SETUP_METHODS = new Set(["session/new", "session/load", "session/resume"]);
const CLOSE_METHOD = "session/close";
const SET_MODEL_METHOD = "session/set_model";
const INVALID_PARAMS = -32602;
const PLACEHOLDER_IDS = new Set(["default", "acp-default"]);

const isObject = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v);
const asId = (v) => (typeof v === "string" && v.trim() !== "" ? v.trim() : "");
const requestKey = (id) => `${typeof id}:${String(id)}`;
const isEditorId = (id) => typeof id === "string" || typeof id === "number";

function listedModels(response) {
  if (Array.isArray(response)) return response;
  if (isObject(response)) {
    for (const key of ["models", "data", "items"]) {
      if (Array.isArray(response[key])) return response[key];
    }
  }
  return [];
}

function catalogFrom(response) {
  const out = [];
  const seen = new Set();
  for (const model of listedModels(response)) {
    if (!isObject(model)) continue;
    if (typeof model.provider !== "string" || model.provider.trim() !== PROVIDER) continue;
    const id =
      typeof model.id === "string" && model.id.trim() !== ""
        ? model.id.trim()
        : typeof model.slug === "string" && model.slug.trim() !== ""
          ? model.slug.trim()
          : "";
    if (id === "" || PLACEHOLDER_IDS.has(id) || seen.has(id)) continue;
    seen.add(id);
    const name = typeof model.display_name === "string" && model.display_name.trim() !== "" ? model.display_name.trim() : id;
    out.push({ modelId: id, name });
  }
  return out;
}

export function createPicker() {
  let catalog = [];
  let catalogIds = new Set();
  const selections = new Map(); // sessionId -> explicit choice or setup default
  const pending = new Map(); // editor request key -> { method, sessionId }

  function request(frame) {
    if (!isObject(frame) || typeof frame.method !== "string" || !isEditorId(frame.id)) return null;
    const params = isObject(frame.params) ? frame.params : {};

    if (SETUP_METHODS.has(frame.method) || frame.method === CLOSE_METHOD) {
      pending.set(requestKey(frame.id), { method: frame.method, sessionId: asId(params.sessionId) });
      return null;
    }

    if (frame.method !== SET_MODEL_METHOD) return null;
    const sessionId = asId(params.sessionId);
    const modelId = asId(params.modelId);
    if (sessionId === "" || modelId === "" || !selections.has(sessionId) || !catalogIds.has(modelId)) {
      return {
        jsonrpc: "2.0",
        id: frame.id,
        error: { code: INVALID_PARAMS, message: "Unknown session or model" },
      };
    }
    selections.set(sessionId, modelId);
    return { jsonrpc: "2.0", id: frame.id, result: {} };
  }

  function response(frame) {
    if (!isObject(frame) || !isEditorId(frame.id) || typeof frame.method === "string") return frame;
    const key = requestKey(frame.id);
    const tracked = pending.get(key);
    if (!tracked) return frame;
    pending.delete(key);
    if (frame.error !== undefined) return frame;

    if (tracked.method === CLOSE_METHOD) {
      if (tracked.sessionId !== "") selections.delete(tracked.sessionId);
      return frame;
    }

    const result = isObject(frame.result) ? frame.result : null;
    if (!result) return frame;
    const sessionId = asId(result.sessionId) || tracked.sessionId;
    if (sessionId === "") return frame;
    if (tracked.sessionId !== "" && tracked.sessionId !== sessionId && selections.has(tracked.sessionId)) {
      selections.set(sessionId, selections.get(tracked.sessionId));
      selections.delete(tracked.sessionId);
    }

    // Empty discovery keeps stock default behavior: no models block at all.
    if (catalog.length === 0) return frame;
    // Remember the advertised setup default so T3 can skip set_model for it.
    if (!selections.has(sessionId)) selections.set(sessionId, catalog[0].modelId);
    const chosen = selections.get(sessionId);
    return {
      ...frame,
      result: {
        ...result,
        models: {
          currentModelId: chosen !== undefined ? chosen : catalog[0].modelId,
          availableModels: catalog.map((entry) => ({ modelId: entry.modelId, name: entry.name })),
        },
      },
    };
  }

  function setCatalog(frameOrList) {
    catalog = catalogFrom(frameOrList);
    catalogIds = new Set(catalog.map((entry) => entry.modelId));
    return catalog.length;
  }

  function modelFor(sessionId) {
    const id = asId(sessionId);
    return id === "" ? undefined : selections.get(id);
  }

  return { setCatalog, request, response, modelFor };
}

// Offline selfcheck: node iii-picker-state.mjs --selfcheck
function selfcheck() {
  const fail = (msg) => {
    console.error(`SELFCHECK FAIL: ${msg}`);
    process.exit(1);
  };
  const ok = (cond, msg) => {
    if (!cond) fail(msg);
  };
  const catalog = {
    models: [
      { provider: "openai-siwc", id: "default", display_name: "Default" },
      { provider: "openai-siwc", id: "a-slug", display_name: "A" },
      { provider: "other", id: "nope" },
      { provider: "openai-siwc", id: "b-slug" },
      { provider: "openai-siwc", id: "acp-default", display_name: "ACP default" },
      { provider: "openai-siwc", id: "a-slug", display_name: "dup" },
    ],
  };

  // Array and {models} both accepted; filtering, dedupe, router order.
  let p = createPicker();
  ok(p.setCatalog(catalog) === 2, "catalog filter");
  ok(p.setCatalog([{ provider: "openai-siwc", id: "default" }, { provider: "openai-siwc", id: "z" }]) === 1, "array catalog");
  p = createPicker();
  p.setCatalog(catalog);

  // Mixed request IDs, reordered responses.
  ok(p.request({ jsonrpc: "2.0", id: 1, method: "session/new", params: {} }) === null, "new passthrough");
  ok(p.request({ jsonrpc: "2.0", id: "x", method: "session/new", params: {} }) === null, "string id passthrough");
  const r2 = p.response({ jsonrpc: "2.0", id: "x", result: { sessionId: "s2" } });
  const r1 = p.response({ jsonrpc: "2.0", id: 1, result: { sessionId: "s1" } });
  ok(r2.result.models.currentModelId === "a-slug", "default is first slug");
  ok(r1.result.models.availableModels.length === 2, "available models listed");
  ok(r2.result.models.availableModels[0].modelId === "a-slug", "router order kept");
  ok(p.modelFor("s1") === "a-slug", "setup default recorded");

  // Valid choice, isolation, invalid choice keeps state.
  const good = p.request({ jsonrpc: "2.0", id: 7, method: "session/set_model", params: { sessionId: "s1", modelId: "b-slug" } });
  ok(good.result && good.id === 7, "valid set_model replies locally");
  ok(p.modelFor("s1") === "b-slug" && p.modelFor("s2") === "a-slug", "sessions isolated");
  const bad = p.request({ jsonrpc: "2.0", id: 8, method: "session/set_model", params: { sessionId: "s1", modelId: "nope" } });
  ok(bad.error && bad.error.code === -32602, "invalid model rejected");
  ok(p.modelFor("s1") === "b-slug", "rejected choice keeps selection");
  const badSession = p.request({ jsonrpc: "2.0", id: 9, method: "session/set_model", params: { modelId: "a-slug" } });
  ok(badSession.error && badSession.error.code === -32602, "missing session rejected");
  const unknownSession = p.request({ jsonrpc: "2.0", id: 10, method: "session/set_model", params: { sessionId: "ghost", modelId: "a-slug" } });
  ok(unknownSession.error && unknownSession.error.code === -32602, "unknown session rejected");

  // Load keeps the saved selection; a new child sessionId adopts it.
  p.request({ jsonrpc: "2.0", id: "L", method: "session/load", params: { sessionId: "s1" } });
  const load = p.response({ jsonrpc: "2.0", id: "L", result: { sessionId: "s1" } });
  ok(load.result.models.currentModelId === "b-slug", "existing selection preserved");

  // Errors and non-tracked frames pass through untouched.
  const err = { jsonrpc: "2.0", id: 1, error: { code: -1, message: "boom" } };
  ok(p.response(err) === err, "error passthrough");
  const note = { jsonrpc: "2.0", method: "session/update" };
  ok(p.response(note) === note && p.request(note) === null, "notification passthrough");
  const reverse = { jsonrpc: "2.0", id: 42, method: "fs/read_text_file", params: {} };
  ok(p.response(reverse) === reverse, "reverse call passthrough");

  // Optional sessionId on setup, then close clears only that session.
  p.request({ jsonrpc: "2.0", id: 11, method: "session/resume", params: { sessionId: "s2" } });
  ok(p.response({ jsonrpc: "2.0", id: 11, result: {} }).result.models.currentModelId === "a-slug", "params sessionId used");
  p.request({ jsonrpc: "2.0", id: 12, method: "session/close", params: { sessionId: "s1" } });
  p.response({ jsonrpc: "2.0", id: 12, result: {} });
  ok(p.modelFor("s1") === undefined, "closed session cleared");
  const closedSession = p.request({ jsonrpc: "2.0", id: 13, method: "session/set_model", params: { sessionId: "s1", modelId: "a-slug" } });
  ok(closedSession.error && closedSession.error.code === -32602, "closed session rejected");

  // Failed close keeps a known session and its selection.
  p.request({ jsonrpc: "2.0", id: 14, method: "session/new", params: {} });
  p.response({ jsonrpc: "2.0", id: 14, result: { sessionId: "s3" } });
  ok(p.modelFor("s3") === "a-slug", "new session default recorded");
  p.request({ jsonrpc: "2.0", id: 15, method: "session/set_model", params: { sessionId: "s3", modelId: "b-slug" } });
  p.request({ jsonrpc: "2.0", id: 16, method: "session/close", params: { sessionId: "s3" } });
  p.response({ jsonrpc: "2.0", id: 16, error: { code: -1, message: "no" } });
  ok(p.modelFor("s3") === "b-slug", "failed close keeps selection");

  // Empty discovery leaves stock behavior alone.
  const empty = createPicker();
  empty.setCatalog({ models: [] });
  empty.request({ jsonrpc: "2.0", id: 1, method: "session/new", params: {} });
  ok(empty.response({ jsonrpc: "2.0", id: 1, result: { sessionId: "s" } }).result.models === undefined, "empty catalog passthrough");
  ok(empty.modelFor("s") === undefined, "empty catalog records nothing");

  console.log("selfcheck ok");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.includes("--selfcheck")) selfcheck();
}
