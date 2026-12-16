#!/usr/bin/env node
// Official OpenAI SIWC provider worker for iii llm-router (provider id openai-siwc).
// Node.js v22 ESM. Run --selfcheck for offline checks (no engine, no network, no secrets).

import { randomBytes } from "node:crypto";
import { chmod, lstat, open, readFile, rename, unlink } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import {
  SiwcCredentialsMissingError,
  SiwcReauthRequiredError,
  ensurePrivateDir,
  redactSecrets,
  refreshAccessToken,
  resolveConfigPaths,
} from "./lib/siwc-auth.mjs";
import {
  SIWC_MODELS_URL,
  SIWC_RESPONSES_URL,
  SiwcResponsesError,
  buildSiwcResponsesBody,
  buildToolNameMap,
  classifySiwcHttpError,
  createSseEventTranslator,
  parseSiwcModelsCatalog,
} from "./lib/siwc-responses.mjs";

export const PROVIDER_ID = "openai-siwc";
export const FIXED_ENGINE_URL = "ws://127.0.0.1:49134";
export const ROUTER_BINDING_FILENAME = "provider-openai-siwc.router-binding.json";
const ROUTER_BINDING_TOKEN_RE = /^[A-Za-z0-9._~-]{8,256}$/;

export function resolveRouterBindingPath(configPaths) {
  const configDir = configPaths?.configDir;
  if (typeof configDir !== "string" || !configDir) {
    throw new Error("config directory is required for router binding");
  }
  return path.join(configDir, ROUTER_BINDING_FILENAME);
}

export function parseRouterBinding(rawText) {
  let parsed;
  try {
    parsed = JSON.parse(String(rawText ?? ""));
  } catch {
    return { ok: false, reason: "invalid_json" };
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { ok: false, reason: "invalid_shape" };
  }
  if (parsed.version !== 1) return { ok: false, reason: "invalid_version" };
  if (parsed.provider !== PROVIDER_ID) return { ok: false, reason: "provider_mismatch" };
  if (typeof parsed.token !== "string" || !ROUTER_BINDING_TOKEN_RE.test(parsed.token)) {
    return { ok: false, reason: "invalid_token" };
  }
  return { ok: true, token: parsed.token };
}

function serializeRouterBinding(token) {
  return `${JSON.stringify({ version: 1, provider: PROVIDER_ID, token }, null, 2)}\n`;
}

async function readStoredRouterBinding(bindingPath) {
  let st;
  try {
    st = await lstat(bindingPath);
  } catch (err) {
    if (err?.code === "ENOENT") return { status: "missing" };
    return { status: "invalid", reason: "inspect_failed" };
  }
  if (st.isSymbolicLink() || !st.isFile()) {
    return { status: "invalid", reason: "not_regular_file" };
  }
  if ((st.mode & 0o777) !== 0o600) {
    try {
      await chmod(bindingPath, 0o600);
    } catch {
      return { status: "invalid", reason: "permissions" };
    }
  }
  let raw;
  try {
    raw = await readFile(bindingPath, "utf8");
  } catch {
    return { status: "invalid", reason: "read_failed" };
  }
  const parsed = parseRouterBinding(raw);
  if (!parsed.ok) return { status: "invalid", reason: parsed.reason };
  return { status: "present", token: parsed.token };
}

async function writeRouterBindingAtomic(bindingPath, token) {
  const dir = path.dirname(bindingPath);
  await ensurePrivateDir(dir);
  try {
    const st = await lstat(bindingPath);
    if (st.isSymbolicLink() || !st.isFile()) {
      throw new Error("router binding path is not a regular file");
    }
  } catch (err) {
    if (err?.code !== "ENOENT") throw err;
  }
  const tmpPath = path.join(
    dir,
    `.router-binding.tmp.${process.pid}.${randomBytes(8).toString("hex")}`,
  );
  let handle;
  try {
    handle = await open(tmpPath, "wx", 0o600);
    await handle.writeFile(serializeRouterBinding(token), "utf8");
    await handle.sync();
    await handle.chmod(0o600);
    await handle.close();
    handle = null;
    await rename(tmpPath, bindingPath);
  } catch (err) {
    if (handle) await handle.close().catch(() => {});
    await unlink(tmpPath).catch(() => {});
    throw new Error("router binding write failed");
  }
}

export function resolveAbortKey(input) {
  if (!input || typeof input !== "object") return "";
  for (const candidate of [input.request_id, input.resolution_key, input.session_id]) {
    if (typeof candidate === "string" && candidate) return candidate;
  }
  return "";
}

export function resolveEngineUrl(env = process.env) {
  const configured = env?.III_URL;
  if (
    configured !== undefined &&
    configured !== null &&
    configured !== "" &&
    configured !== FIXED_ENGINE_URL
  ) {
    throw new Error(`III_URL must be ${FIXED_ENGINE_URL}`);
  }
  return FIXED_ENGINE_URL;
}

export function buildProviderDeclaration() {
  return {
    id: PROVIDER_ID,
    display_name: "ChatGPT (Official SIWC)",
    credential_env_var: null,
    credential_optional: true,
    supports_model_listing: true,
    defaults: { api_url: SIWC_RESPONSES_URL },
    default_models: ["gpt-5.4", "gpt-5.2", "gpt-5.1", "gpt-5"],
  };
}

export function buildRegisterPayload(registrationToken) {
  const payload = buildProviderDeclaration();
  if (typeof registrationToken === "string" && registrationToken) {
    payload.token = registrationToken;
  }
  return payload;
}

export function createAbortRegistry() {
  const controllers = new Map();
  return {
    register(key, controller) {
      if (typeof key !== "string" || !key) return;
      controllers.set(key, controller);
    },
    release(key, controller) {
      if (typeof key !== "string" || !key) return;
      if (controllers.get(key) === controller) controllers.delete(key);
    },
    abort(requestId) {
      if (typeof requestId !== "string" || !requestId) return false;
      const controller = controllers.get(requestId);
      if (!controller) return false;
      controller.abort("cancelled");
      return true;
    },
    get size() {
      return controllers.size;
    },
  };
}

export function createFrameChannel(writerRef) {
  if (
    !writerRef ||
    (typeof writerRef.send !== "function" && typeof writerRef.write !== "function")
  ) {
    throw new Error("writer_ref must be a writable channel");
  }
  return {
    async send(frame) {
      if (typeof writerRef.send === "function") await writerRef.send(frame);
      else await writerRef.write(JSON.stringify(frame));
    },
    async close() {
      if (typeof writerRef.close === "function") {
        try {
          await writerRef.close();
        } catch {
          // The reader may already have left.
        }
      }
    },
  };
}

export async function sendFrames(channel, frames) {
  for (const frame of frames) await channel.send(frame);
}

function isAuthRequiredError(err) {
  const name = err?.name || "";
  return (
    err instanceof SiwcReauthRequiredError ||
    err instanceof SiwcCredentialsMissingError ||
    name === "SiwcReauthRequiredError" ||
    name === "SiwcCredentialsMissingError"
  );
}

function safeMessage(value, fallback) {
  const raw = typeof value === "string" && value ? value : fallback;
  const text = redactSecrets(raw)
    .replace(/[\u0000-\u001f\u007f]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return text ? text.slice(0, 500) : fallback;
}

function defaultErrorMessage(kind) {
  if (kind === "auth_expired") return "ChatGPT authorization expired";
  if (kind === "rate_limited") return "ChatGPT rate limit reached";
  if (kind === "context_overflow") return "Context length exceeded";
  if (kind === "permanent") return "SIWC request failed";
  return "SIWC transient failure";
}

export function makeErrorFrame(info, context = {}) {
  const kind = typeof info?.kind === "string" && info.kind ? info.kind : "transient";
  const model = typeof context.model === "string" ? context.model : "";
  const provider =
    typeof context.provider === "string" && context.provider
      ? context.provider
      : PROVIDER_ID;
  const timestamp =
    typeof context.timestamp === "number" && Number.isFinite(context.timestamp)
      ? context.timestamp
      : Date.now();
  const error = {
    role: "assistant",
    content: [],
    stop_reason: "error",
    model,
    provider,
    timestamp,
    error_kind: kind,
    error_message: safeMessage(info?.message, defaultErrorMessage(kind)),
  };
  if (
    info?.error_details &&
    typeof info.error_details === "object" &&
    !Array.isArray(info.error_details)
  ) {
    error.error_details = { ...info.error_details };
  }
  return { type: "error", error };
}

export function normalizeErrorFrame(frame, context = {}) {
  if (!frame || typeof frame !== "object" || frame.type !== "error") return frame;
  const err = frame.error && typeof frame.error === "object" ? frame.error : {};
  if (
    err.role === "assistant" &&
    Array.isArray(err.content) &&
    err.stop_reason === "error" &&
    typeof err.model === "string" &&
    typeof err.provider === "string" &&
    typeof err.timestamp === "number" &&
    typeof err.error_kind === "string" &&
    typeof err.error_message === "string"
  ) {
    return frame;
  }
  return makeErrorFrame(
    {
      kind:
        typeof err.error_kind === "string"
          ? err.error_kind
          : typeof err.kind === "string"
            ? err.kind
            : "transient",
      message:
        typeof err.error_message === "string"
          ? err.error_message
          : typeof err.message === "string"
            ? err.message
            : undefined,
      error_details: err.error_details,
    },
    context,
  );
}

function isBindingRejection(err) {
  const parts = [];
  for (const field of [err?.code, err?.name, err?.message, err?.data, err?.details]) {
    if (typeof field === "string") parts.push(field);
  }
  const haystack = parts.join(" ").toLowerCase();
  return (
    haystack.includes("registration_rejected") ||
    haystack.includes("registration token mismatch") ||
    haystack.includes("bound to another worker") ||
    haystack.includes("router/registration_rejected")
  );
}

function safeErrorCode(err) {
  const raw =
    typeof err?.code === "string" && err.code
      ? err.code
      : typeof err?.name === "string"
        ? err.name
        : "";
  const cleaned = raw.replace(/[^A-Za-z0-9_.-]/g, "").slice(0, 80);
  return cleaned || "error";
}

function classifyThrownError(err) {
  if (isAuthRequiredError(err)) {
    return {
      kind: "auth_expired",
      message: "ChatGPT authorization required",
      retryable: false,
      needsRefresh: true,
    };
  }
  if (err instanceof SiwcResponsesError || err?.name === "SiwcResponsesError") {
    return {
      kind: "permanent",
      message: safeMessage(err?.message, "SIWC request rejected"),
    };
  }
  return {
    kind: "transient",
    message: safeMessage(err?.message, "SIWC request failed"),
  };
}

async function cancelBody(response) {
  try {
    await response?.body?.cancel?.();
  } catch {
    // Body may already be consumed or closed.
  }
}

async function loadIiiSdk() {
  try {
    return await import("iii-sdk");
  } catch (err) {
    if (!err || err.code !== "ERR_MODULE_NOT_FOUND") throw err;
    const installed = path.join(
      os.homedir(),
      ".local",
      "share",
      "iii-chatgpt",
      "node_modules",
      "iii-sdk",
      "dist",
      "index.mjs",
    );
    return await import(pathToFileURL(installed).href);
  }
}

async function startWorker() {
  const engineUrl = resolveEngineUrl(process.env);
  const { registerWorker } = await loadIiiSdk();
  const worker = registerWorker(engineUrl, {
    workerName: "provider-openai-siwc",
    workerDescription: "Official OpenAI SIWC provider for llm-router",
  });

  const aborts = createAbortRegistry();
  const configPaths = resolveConfigPaths();
  const bindingPath = resolveRouterBindingPath(configPaths);
  let registrationToken = "";
  let bindingLoaded = false;
  let bindingBlocked = false;
  let registerInFlight = null;

  const log = (message) => {
    process.stdout.write(`${redactSecrets(String(message))}\n`);
  };

  const getAccessToken = async (force = false) => {
    const result = await refreshAccessToken({
      credentialsPath: configPaths.credentialsPath,
      force,
    });
    return result.accessToken;
  };

  const registerWithRouter = () => {
    if (!registerInFlight) {
      registerInFlight = (async () => {
        if (bindingBlocked) {
          throw new Error("router binding unavailable");
        }
        if (!bindingLoaded) {
          const stored = await readStoredRouterBinding(bindingPath);
          if (stored.status === "invalid") {
            bindingBlocked = true;
            log("router binding file is invalid; refusing to declare provider");
            throw new Error("router binding unavailable");
          }
          if (stored.status === "present") {
            registrationToken = stored.token;
          }
          bindingLoaded = true;
        }
        let response;
        try {
          response = await worker.call({
            function_id: "router::provider::register",
            payload: buildRegisterPayload(registrationToken),
          });
        } catch (err) {
          if (isBindingRejection(err)) {
            bindingBlocked = true;
            log("router rejected provider binding; failing closed");
            throw new Error("router binding unavailable");
          }
          log(`provider declaration call failed (${safeErrorCode(err)})`);
          throw err;
        }
        if (!response || response.ok === false) {
          bindingBlocked = true;
          log("router declaration was not acknowledged; failing closed");
          throw new Error("router binding unavailable");
        }
        const issued = response.registration_token;
        if (typeof issued !== "string" || !ROUTER_BINDING_TOKEN_RE.test(issued)) {
          bindingBlocked = true;
          log("router declaration response had no usable binding; failing closed");
          throw new Error("router binding unavailable");
        }
        if (issued !== registrationToken) {
          registrationToken = issued;
          try {
            await writeRouterBindingAtomic(bindingPath, issued);
          } catch {
            log("failed to persist router binding; failing closed");
            bindingBlocked = true;
            throw new Error("router binding unavailable");
          }
        }
        log("provider declared to llm-router");
      })().finally(() => {
        registerInFlight = null;
      });
    }
    return registerInFlight;
  };

  const reconcileModels = async (models) => {
    if (bindingBlocked) throw new Error("router binding unavailable");
    if (!registrationToken) await registerWithRouter();
    await worker.call({
      function_id: "router::models::reconcile",
      payload: {
        provider: PROVIDER_ID,
        token: registrationToken,
        models,
      },
    });
  };

  const reconcileSafely = async (models) => {
    try {
      await reconcileModels(models);
      return true;
    } catch (err) {
      log(`model catalog reconcile failed (${safeErrorCode(err)})`);
      return false;
    }
  };

  const fetchModelsWithToken = (accessToken) =>
    fetch(SIWC_MODELS_URL, {
      method: "GET",
      redirect: "error",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        Accept: "application/json",
      },
    });

  const refreshModels = async () => {
    let accessToken;
    try {
      accessToken = await getAccessToken(false);
    } catch (err) {
      if (isAuthRequiredError(err)) {
        await reconcileSafely([]);
        return { ok: true, count: 0 };
      }
      log("model refresh token error");
      return { ok: false, count: 0 };
    }

    try {
      let response = await fetchModelsWithToken(accessToken);
      if (response.status === 401) {
        await cancelBody(response);
        accessToken = await getAccessToken(true);
        response = await fetchModelsWithToken(accessToken);
      }
      if (!response.ok) {
        await cancelBody(response);
        log(`model catalog request failed (HTTP ${Number(response.status) || 0})`);
        return { ok: false, count: 0 };
      }
      let json;
      try {
        json = await response.json();
      } catch {
        log("model catalog response was not valid JSON");
        return { ok: false, count: 0 };
      }
      const models = parseSiwcModelsCatalog(json, PROVIDER_ID);
      const reconciled = await reconcileSafely(models);
      return reconciled
        ? { ok: true, count: models.length }
        : { ok: false, count: models.length };
    } catch (err) {
      if (isAuthRequiredError(err)) {
        await reconcileSafely([]);
        return { ok: true, count: 0 };
      }
      log("model catalog refresh failed");
      return { ok: false, count: 0 };
    }
  };

  const postResponses = (body, accessToken, signal) =>
    fetch(SIWC_RESPONSES_URL, {
      method: "POST",
      redirect: "error",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },
      body: JSON.stringify(body),
      signal,
    });

  const handleStream = async (input) => {
    if (!input || typeof input !== "object") {
      throw new Error("stream input required");
    }
    const baseChannel = createFrameChannel(input.writer_ref);
    const model = typeof input.model === "string" ? input.model : "";
    const abortKey = resolveAbortKey(input);
    const controller = new AbortController();
    aborts.register(abortKey, controller);
    const errorContext = () => ({
      model,
      provider: PROVIDER_ID,
      timestamp: Date.now(),
    });

    let terminalSent = false;
    const send = async (frame) => {
      if (terminalSent) return;
      const outgoing =
        frame && frame.type === "error"
          ? normalizeErrorFrame(frame, errorContext())
          : frame;
      if (outgoing && (outgoing.type === "done" || outgoing.type === "error")) {
        terminalSent = true;
      }
      await baseChannel.send(outgoing);
    };
    const channel = { send };

    try {
      let body;
      try {
        body = buildSiwcResponsesBody(input);
      } catch (err) {
        try {
          await send(makeErrorFrame(classifyThrownError(err), errorContext()));
        } catch {
          // Writer may already be closed.
        }
        return { ok: true };
      }

      try {
        let accessToken = await getAccessToken(false);
        let response = await postResponses(body, accessToken, controller.signal);
        if (response.status === 401) {
          await cancelBody(response);
          accessToken = await getAccessToken(true);
          response = await postResponses(body, accessToken, controller.signal);
        }
        if (!response.ok) {
          let text = "";
          try {
            text = await response.text();
          } catch {
            text = "";
          }
          const info = classifySiwcHttpError(Number(response.status) || 0, text);
          if (info.kind === "auth_expired") {
            info.message = "ChatGPT authorization expired";
          } else if (info.kind === "rate_limited") {
            info.message = "ChatGPT usage limit reached";
          }
          await send(makeErrorFrame(info, errorContext()));
          return { ok: true };
        }

        const translator = createSseEventTranslator({
          model,
          provider: PROVIDER_ID,
          toolNameMap: buildToolNameMap(input.tools),
          nowMs: Date.now,
        });
        const responseBody = response.body;
        if (!responseBody || typeof responseBody.getReader !== "function") {
          await sendFrames(channel, translator.finish());
          return { ok: true };
        }

        const reader = responseBody.getReader();
        const decoder = new TextDecoder();
        try {
          for (;;) {
            const { done, value } = await reader.read();
            if (done) break;
            const chunk = decoder.decode(value, { stream: true });
            if (chunk) await sendFrames(channel, translator.pushChunk(chunk));
          }
          const tail = decoder.decode();
          if (tail) await sendFrames(channel, translator.pushChunk(tail));
          await sendFrames(channel, translator.finish());
        } finally {
          try {
            reader.releaseLock();
          } catch {
            // Lock may already be released.
          }
        }
        if (!terminalSent) {
          await send(
            makeErrorFrame(
              {
                kind: "transient",
                message: "SIWC stream ended before completion",
              },
              errorContext(),
            ),
          );
        }
        return { ok: true };
      } catch (err) {
        if (!terminalSent) {
          const info = controller.signal.aborted
            ? { kind: "transient", message: "Request aborted", retryable: false }
            : classifyThrownError(err);
          try {
            await send(makeErrorFrame(info, errorContext()));
          } catch {
            // Writer may already be closed.
          }
        }
        return { ok: true };
      }
    } finally {
      aborts.release(abortKey, controller);
      await baseChannel.close();
    }
  };

  const handleAbort = (input) => {
    const requestId =
      input && typeof input.request_id === "string" ? input.request_id : "";
    return { aborted: aborts.abort(requestId) };
  };

  const handleRouterReady = async () => {
    try {
      await registerWithRouter();
      if (!bindingBlocked) await refreshModels();
    } catch {
      log("router ready handling failed");
    }
    return { ok: true };
  };

  worker.registerFunction(
    "provider::openai-siwc::stream",
    handleStream,
    { description: "Stream an assistant response through official OpenAI SIWC Responses." },
  );
  worker.registerFunction(
    "provider::openai-siwc::refresh_models",
    () => refreshModels(),
    { description: "Refresh the SIWC model catalog with llm-router." },
  );
  worker.registerFunction(
    "provider::openai-siwc::abort",
    handleAbort,
    { description: "Abort an in-flight SIWC request." },
  );
  worker.registerFunction(
    "provider::openai-siwc::on_router_ready",
    handleRouterReady,
    { description: "Re-declare and refresh models when llm-router is ready." },
  );

  try {
    worker.observe("router::on-ready", "provider::openai-siwc::on_router_ready");
  } catch (err) {
    log(`router ready observer setup failed (${safeErrorCode(err)})`);
  }

  const initialRegister = async () => {
    for (let attempt = 0; attempt < 30; attempt += 1) {
      try {
        await registerWithRouter();
        if (!bindingBlocked) await refreshModels();
        return;
      } catch (err) {
        if (bindingBlocked) {
          log("provider declaration stopped: router binding failed closed");
          return;
        }
        log(
          `waiting for llm-router to accept provider declaration (attempt ${attempt + 1}, ${safeErrorCode(err)})`,
        );
        await new Promise((resolve) =>
          setTimeout(resolve, Math.min(2000, 500 * (attempt + 1))),
        );
      }
    }
    log("provider declaration gave up after bounded retries; waiting for router ready event");
  };

  void initialRegister();
}

function selfcheckAssert(condition, label) {
  if (!condition) throw new Error(`selfcheck failed: ${label}`);
}

async function runSelfcheck() {
  const declaration = buildProviderDeclaration();
  selfcheckAssert(declaration.id === "openai-siwc", "declaration id");
  selfcheckAssert(
    declaration.display_name === "ChatGPT (Official SIWC)",
    "declaration display_name",
  );
  selfcheckAssert(declaration.credential_env_var === null, "declaration credential_env_var");
  selfcheckAssert(declaration.credential_optional === true, "declaration credential_optional");
  selfcheckAssert(declaration.supports_model_listing === true, "declaration supports_model_listing");
  selfcheckAssert(
    declaration.defaults?.api_url === SIWC_RESPONSES_URL,
    "declaration defaults api_url",
  );
  selfcheckAssert(
    declaration.default_models.join(",") === "gpt-5.4,gpt-5.2,gpt-5.1,gpt-5",
    "declaration default_models",
  );
  const emptyPayload = buildRegisterPayload();
  selfcheckAssert(
    !Object.prototype.hasOwnProperty.call(emptyPayload, "token") &&
      !Object.prototype.hasOwnProperty.call(emptyPayload, "registration_token"),
    "register payload omits empty token",
  );
  const boundPayload = buildRegisterPayload("binding-token-1");
  selfcheckAssert(
    boundPayload.token === "binding-token-1" &&
      !Object.prototype.hasOwnProperty.call(boundPayload, "registration_token"),
    "register payload uses token field",
  );

  selfcheckAssert(
    resolveRouterBindingPath({ configDir: "/tmp/iii" }) ===
      "/tmp/iii/provider-openai-siwc.router-binding.json",
    "router binding path is dedicated in config dir",
  );
  let bindingRejected = false;
  try {
    resolveRouterBindingPath({});
  } catch {
    bindingRejected = true;
  }
  selfcheckAssert(bindingRejected, "router binding path requires config dir");
  selfcheckAssert(
    parseRouterBinding(
      JSON.stringify({
        version: 1,
        provider: "openai-siwc",
        token: "binding-token-1",
      }),
    ).ok === true,
    "router binding parses valid file",
  );
  for (const invalid of [
    "",
    "not-json",
    JSON.stringify({ version: 2, provider: "openai-siwc", token: "binding-token-1" }),
    JSON.stringify({ version: 1, provider: "other", token: "binding-token-1" }),
    JSON.stringify({ version: 1, provider: "openai-siwc", token: "" }),
  ]) {
    selfcheckAssert(parseRouterBinding(invalid).ok === false, "router binding rejects invalid");
  }

  selfcheckAssert(
    resolveAbortKey({
      request_id: "req-1",
      resolution_key: "res-1",
      session_id: "sess-1",
    }) === "req-1",
    "abort key prefers request_id",
  );
  selfcheckAssert(
    resolveAbortKey({ resolution_key: "res-1", session_id: "sess-1" }) === "res-1",
    "abort key falls back to resolution_key",
  );
  selfcheckAssert(
    resolveAbortKey({ session_id: "sess-1" }) === "sess-1",
    "abort key falls back to session_id",
  );
  selfcheckAssert(resolveAbortKey({}) === "", "abort key empty");

  const errorFrame = makeErrorFrame(
    {
      kind: "rate_limited",
      message: "usage limit reached",
      error_details: { usage_limit: true },
    },
    { model: "gpt-5", provider: PROVIDER_ID, timestamp: 1234 },
  );
  selfcheckAssert(errorFrame.type === "error", "error frame type");
  selfcheckAssert(errorFrame.error?.role === "assistant", "error frame role");
  selfcheckAssert(Array.isArray(errorFrame.error?.content) && errorFrame.error.content.length === 0, "error frame content");
  selfcheckAssert(errorFrame.error?.stop_reason === "error", "error frame stop_reason");
  selfcheckAssert(errorFrame.error?.model === "gpt-5", "error frame model");
  selfcheckAssert(errorFrame.error?.provider === PROVIDER_ID, "error frame provider");
  selfcheckAssert(errorFrame.error?.timestamp === 1234, "error frame timestamp");
  selfcheckAssert(errorFrame.error?.error_kind === "rate_limited", "error frame error_kind");
  selfcheckAssert(errorFrame.error?.error_message === "usage limit reached", "error frame error_message");
  selfcheckAssert(errorFrame.error?.error_details?.usage_limit === true, "error frame error_details");
  const normalizedError = normalizeErrorFrame(
    {
      type: "error",
      error: {
        error_kind: "transient",
        error_message: "stream broke",
      },
    },
    { model: "gpt-5.2", provider: PROVIDER_ID, timestamp: 1234 },
  );
  selfcheckAssert(normalizedError.error?.role === "assistant", "normalized error role");
  selfcheckAssert(normalizedError.error?.model === "gpt-5.2", "normalized error model");
  selfcheckAssert(normalizedError.error?.stop_reason === "error", "normalized error stop_reason");
  selfcheckAssert(normalizedError.error?.error_kind === "transient", "normalized error kind");

  selfcheckAssert(
    resolveEngineUrl({}) === FIXED_ENGINE_URL,
    "engine url defaults to fixed loopback",
  );
  selfcheckAssert(
    resolveEngineUrl({ III_URL: FIXED_ENGINE_URL }) === FIXED_ENGINE_URL,
    "engine url accepts fixed loopback",
  );
  for (const bad of [
    "ws://localhost:49134",
    "ws://192.168.1.20:49134",
    "wss://127.0.0.1:49134",
    "ws://127.0.0.1:49135",
    "http://127.0.0.1:49134",
  ]) {
    let rejected = false;
    try {
      resolveEngineUrl({ III_URL: bad });
    } catch {
      rejected = true;
    }
    selfcheckAssert(rejected, `engine url rejects ${bad}`);
  }

  const sent = [];
  let closed = false;
  const mockWriter = {
    async send(frame) {
      sent.push(frame);
    },
    async close() {
      closed = true;
    },
  };
  const channel = createFrameChannel(mockWriter);
  const sampleFrames = [
    {
      type: "start",
      partial: {
        role: "assistant",
        content: [],
        provider: "openai-siwc",
        model: "gpt-5",
        usage: {
          input_tokens: 0,
          output_tokens: 0,
          total_tokens: 0,
          cache_read_tokens: 0,
          reasoning_tokens: 0,
        },
        stop_reason: null,
        timestamp: 1,
      },
    },
    { type: "text_delta", delta: "hello" },
    {
      type: "done",
      message: {
        role: "assistant",
        content: [{ type: "text", text: "hello" }],
        provider: "openai-siwc",
        model: "gpt-5",
        usage: {
          input_tokens: 1,
          output_tokens: 1,
          total_tokens: 2,
          cache_read_tokens: 0,
          reasoning_tokens: 0,
        },
        stop_reason: "end",
        timestamp: 1,
      },
    },
  ];
  await sendFrames(channel, sampleFrames);
  await channel.close();
  selfcheckAssert(closed, "mock channel closed");
  selfcheckAssert(sent.length === 3, "mock channel frame count");
  selfcheckAssert(sent[0] === sampleFrames[0], "mock channel frame 0");
  selfcheckAssert(sent[1] === sampleFrames[1], "mock channel frame 1");
  selfcheckAssert(sent[2] === sampleFrames[2], "mock channel frame 2");

  const aborts = createAbortRegistry();
  const controller = new AbortController();
  const abortKey = resolveAbortKey({
    request_id: "req-1",
    resolution_key: "res-1",
  });
  aborts.register(abortKey, controller);
  selfcheckAssert(aborts.size === 1, "abort registry register");
  selfcheckAssert(aborts.abort("req-1") === true, "abort registry abort hit");
  selfcheckAssert(controller.signal.aborted === true, "abort registry signal aborted");
  const other = new AbortController();
  aborts.release("req-1", other);
  selfcheckAssert(aborts.size === 1, "abort registry ignores wrong release");
  aborts.release("req-1", controller);
  selfcheckAssert(aborts.size === 0, "abort registry release");
  selfcheckAssert(aborts.abort("req-1") === false, "abort registry abort miss");
  aborts.register("", controller);
  selfcheckAssert(aborts.size === 0, "abort registry ignores empty key");

  return true;
}

const isMain =
  typeof process !== "undefined" &&
  process.argv &&
  process.argv[1] &&
  pathToFileURL(process.argv[1]).href === import.meta.url;

if (isMain) {
  if (process.argv.includes("--selfcheck")) {
    runSelfcheck()
      .then(() => {
        console.log("provider-openai-siwc selfcheck ok");
      })
      .catch((error) => {
        console.error(
          `provider-openai-siwc selfcheck failed: ${redactSecrets(error?.message || "unknown error")}`,
        );
        process.exitCode = 1;
      });
  } else {
    startWorker().catch((error) => {
      console.error(
        `provider-openai-siwc failed to start: ${redactSecrets(error?.message || error)}`,
      );
      process.exitCode = 1;
    });
  }
}
