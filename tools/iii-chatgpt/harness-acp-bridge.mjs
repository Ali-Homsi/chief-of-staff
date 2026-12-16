#!/usr/bin/env node
// Native harness external-brain bridge for iii-acp.
// Run --selfcheck for offline contract checks (zero network, zero real state).

const ENGINE_URL = "ws://127.0.0.1:49134";
const PROVIDER = "openai-siwc";
const DEFAULT_TIMEOUT_MS = 600000;
const EVENT_SOURCE = "harness_acp";
const TERMINAL_STATUSES = new Set(["completed", "cancelled", "failed"]);
const MODEL_PLACEHOLDERS = new Set(["default", "acp-default"]);
const TIMEOUT = Symbol("timeout");

function assertSelfcheck(condition, label) {
  if (!condition) throw new Error(`selfcheck failed: ${label}`);
}

function errorMessage(err) {
  const text =
    err instanceof Error ? err.message : typeof err === "string" ? err : String(err);
  return text.length > 500 ? `${text.slice(0, 500)}...` : text;
}

function normalizeTurnStatus(value) {
  const status = String(value ?? "").trim().toLowerCase();
  if (["completed", "complete", "done", "finished", "ok"].includes(status)) return "completed";
  if (["cancelled", "canceled", "aborted", "stopped"].includes(status)) return "cancelled";
  if (["failed", "error", "errored"].includes(status)) return "failed";
  if (["running", "working", "started", "in_progress", "queued", "pending", "awaiting_functions"].includes(status)) {
    return "running";
  }
  if (["idle", "empty", "none"].includes(status)) return "idle";
  return status;
}

function mapLifecycleStatus(status) {
  if (status === "cancelled") return "CANCELLED";
  if (status === "failed") return "FAILED";
  if (status === "completed" || status === "idle") return "FINISHED";
  return "RUNNING";
}

function unwrapObserved(observed) {
  if (!observed || typeof observed !== "object") return {};
  const envelope = observed.input ?? observed.output ?? observed;
  if (!envelope || typeof envelope !== "object") return {};
  if (envelope.event && typeof envelope.event === "object") {
    return { ...envelope, ...envelope.event };
  }
  return envelope;
}

function extractTurnId(data) {
  if (!data || typeof data !== "object") return null;
  const candidates = [
    data.turn_id,
    data.turnId,
    data.origin?.turn_id,
    data.origin?.turnId,
    data.event?.turn_id,
    data.event?.origin?.turn_id,
    data.message?.turn_id,
  ];
  for (const value of candidates) {
    if (typeof value === "string" && value.trim() !== "") return value.trim();
    if (typeof value === "number" && Number.isFinite(value)) return String(value);
  }
  return null;
}

function textFromContent(content, selector = "text") {
  if (typeof content === "string") return selector === "thinking" ? "" : content;
  if (!Array.isArray(content)) return "";
  const parts = [];
  for (const block of content) {
    if (!block || typeof block !== "object") continue;
    const type = block.type ?? block.kind;
    if (selector === "thinking") {
      if (type === "thinking") {
        const thinkingText = typeof block.text === "string" ? block.text : block.thinking;
        if (typeof thinkingText === "string") parts.push(thinkingText);
      }
      continue;
    }
    if (
      (type === "text" || type === "output_text" || type === "input_text" || type === undefined) &&
      typeof block.text === "string"
    ) {
      parts.push(block.text);
    }
  }
  return parts.join("\n");
}

function extractUserText(messages) {
  if (!Array.isArray(messages)) return "";
  const parts = [];
  for (const message of messages) {
    if (!message || typeof message !== "object" || message.role !== "user") continue;
    const text = textFromContent(message.content);
    if (text !== "") parts.push(text);
  }
  return parts.join("\n");
}

function nextDelta(previous, next) {
  if (typeof next !== "string" || next === previous) return "";
  const max = Math.min(previous.length, next.length);
  let index = 0;
  while (index < max && previous[index] === next[index]) index += 1;
  return next.slice(index);
}

function extractFunctionId(block) {
  for (const value of [block.function_id, block.functionId, block.name]) {
    if (typeof value === "string" && value.trim() !== "") return value;
  }
  return "";
}

function extractFunctionCallId(block) {
  for (const value of [block.id, block.function_call_id, block.call_id]) {
    if (typeof value === "string" && value.trim() !== "") return value;
    if (typeof value === "number" && Number.isFinite(value)) return String(value);
  }
  return "";
}

function normalizeArgs(args) {
  if (args && typeof args === "object" && !Array.isArray(args)) return args;
  if (typeof args === "string") {
    try {
      const parsed = JSON.parse(args);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
      return { value: parsed };
    } catch {
      return { _raw: args };
    }
  }
  if (args === undefined || args === null) return {};
  return { value: args };
}

function createTurnTracker(sessionId, { emit = () => {}, onComplete = () => {} } = {}) {
  return {
    sessionId,
    turnId: null,
    seq: 0,
    entries: new Map(),
    startedCalls: new Set(),
    endedCalls: new Set(),
    lastAssistantText: "",
    pendingFrames: [],
    completion: null,
    emitChain: Promise.resolve(),
    emit,
    onComplete,
  };
}

function buildEventId(sessionId, epoch, seq) {
  return `${sessionId}-${epoch}-${String(seq).padStart(6, "0")}`;
}

function emitAssistantEvent(tracker, event, turnIdHint = null) {
  const epoch = tracker.turnId ?? turnIdHint;
  if (epoch === null || epoch === undefined || epoch === "") {
    tracker.pendingFrames.push({ event, turnIdHint });
    return;
  }
  const seq = tracker.seq;
  tracker.seq += 1;
  const epochText = String(epoch);
  tracker.emit({
    session_id: tracker.sessionId,
    event_id: buildEventId(tracker.sessionId, epochText, seq),
    seq,
    epoch: epochText,
    source: EVENT_SOURCE,
    event,
  });
}

function setTrackerTurnId(tracker, turnId) {
  if (turnId === null || turnId === undefined || turnId === "") return;
  if (tracker.turnId !== null) return;
  tracker.turnId = String(turnId);
  const pending = tracker.pendingFrames.splice(0);
  for (const item of pending) emitAssistantEvent(tracker, item.event, item.turnIdHint);
}

function emitFunctionEnd(tracker, source, turnIdHint) {
  const callId = source.function_call_id ?? source.call_id ?? source.id;
  if (!callId || tracker.endedCalls.has(String(callId))) return;
  tracker.endedCalls.add(String(callId));
  let result = textFromContent(source.content);
  if (result === "" && source.details !== undefined && source.details !== null) {
    try {
      result =
        typeof source.details === "string" ? source.details : JSON.stringify(source.details);
    } catch {
      result = String(source.details);
    }
  }
  emitAssistantEvent(
    tracker,
    {
      type: "function_execution_end",
      function_call_id: String(callId),
      is_error: Boolean(source.is_error ?? source.isError ?? false),
      result,
    },
    turnIdHint,
  );
}

function handleSessionMessageEvent(tracker, observed) {
  if (!tracker) return;
  const data = unwrapObserved(observed);
  if (data.session_id !== tracker.sessionId) return;
  const message = data.message;
  if (!message || typeof message !== "object") return;

  const turnHint = extractTurnId(data);
  const entryId = String(data.entry_id ?? message.entry_id ?? "");
  const revisionRaw = data.revision ?? data.event?.revision ?? message.revision;
  const revision = Number.isFinite(Number(revisionRaw)) ? Number(revisionRaw) : 0;
  let state = tracker.entries.get(entryId);
  if (!state) {
    state = { revision: -1, text: "", thinking: "" };
    tracker.entries.set(entryId, state);
  }
  if (revision < state.revision) return;
  state.revision = Math.max(state.revision, revision);

  const role = message.role;
  if (role === "assistant") {
    const content = message.content;
    const thinking = textFromContent(content, "thinking");
    const thinkingDelta = nextDelta(state.thinking, thinking);
    state.thinking = thinking;
    if (thinkingDelta !== "") {
      emitAssistantEvent(
        tracker,
        { type: "message_update", llm_event: { type: "thinking_delta", delta: thinkingDelta } },
        turnHint,
      );
    }

    const text = textFromContent(content);
    const textDelta = nextDelta(state.text, text);
    state.text = text;
    tracker.lastAssistantText = text;
    if (textDelta !== "") {
      emitAssistantEvent(
        tracker,
        { type: "message_update", llm_event: { type: "text_delta", delta: textDelta } },
        turnHint,
      );
    }

    if (Array.isArray(content)) {
      for (const block of content) {
        if (!block || typeof block !== "object") continue;
        const type = block.type ?? block.kind;
        if (
          type === "function_call" ||
          (type === undefined &&
            (block.function_id !== undefined || block.functionId !== undefined))
        ) {
          const callId = extractFunctionCallId(block);
          if (!callId || tracker.startedCalls.has(String(callId))) continue;
          tracker.startedCalls.add(String(callId));
          emitAssistantEvent(
            tracker,
            {
              type: "function_execution_start",
              function_call_id: String(callId),
              function_id: extractFunctionId(block),
              args: normalizeArgs(block.arguments),
            },
            turnHint,
          );
        } else if (type === "function_result") {
          emitFunctionEnd(tracker, block, turnHint);
        }
      }
    }
  } else if (role === "function_result") {
    emitFunctionEnd(tracker, message, turnHint);
  }
}

function handleTurnCompletedEvent(tracker, observed) {
  if (!tracker || tracker.completion) return;
  const data = unwrapObserved(observed);
  if (data.session_id !== tracker.sessionId) return;
  const status = normalizeTurnStatus(data.status ?? data.turn?.status ?? data.event?.status);
  const terminal =
    data.terminal === true || (data.terminal === undefined && TERMINAL_STATUSES.has(status));
  if (!terminal) return;
  const eventTurnId = extractTurnId(data);
  if (
    tracker.turnId !== null &&
    eventTurnId !== null &&
    String(eventTurnId) !== String(tracker.turnId)
  ) {
    return;
  }
  const completion = {
    turnId: eventTurnId ?? tracker.turnId ?? null,
    status: TERMINAL_STATUSES.has(status) ? status : "failed",
    stopReason: data.stop_reason ?? data.event?.stop_reason ?? null,
  };
  tracker.completion = completion;
  tracker.onComplete(completion);
}

function statusReportFrom(response) {
  if (!response || typeof response !== "object") return null;
  if (response.status_report && typeof response.status_report === "object") {
    return response.status_report;
  }
  if (response.report && typeof response.report === "object") return response.report;
  if (response.status && typeof response.status === "object" && !Array.isArray(response.status)) {
    return response.status;
  }
  return response;
}

function statusValueOf(report) {
  if (!report || typeof report !== "object") return "";
  return normalizeTurnStatus(
    report.status ??
      report.session_status ??
      report.turn_status ??
      report.turn?.status ??
      report.turn?.state,
  );
}

function reportHasActiveTurn(report) {
  if (!report || typeof report !== "object") return false;
  const raw =
    report.status ??
    report.session_status ??
    report.turn_status ??
    report.turn?.status ??
    report.turn?.state;
  const status = normalizeTurnStatus(raw);
  if (status === "running") return true;
  if (TERMINAL_STATUSES.has(status) || status === "idle") return false;
  if (status !== "") return true;
  if (
    report.active === true ||
    report.running === true ||
    report.has_active_turn === true ||
    report.expects_wake === true
  ) {
    return true;
  }
  if (report.active_turn && typeof report.active_turn === "object") return true;
  if (typeof report.active_turn_id === "string" && report.active_turn_id !== "") return true;
  if (typeof report.running_turn_id === "string" && report.running_turn_id !== "") return true;
  if (typeof report.turn_id === "string" && report.turn_id !== "" && report.terminal === false) {
    return true;
  }
  return false;
}

// Maps harness::stop + harness::status into iii-acp's stop expectations.
function buildStopResult(stopResponse, statusResponse) {
  const stopped = Boolean(
    stopResponse && (stopResponse.stopping === true || stopResponse.stopped === true),
  );
  const report = statusReportFrom(statusResponse);
  if (!report) return { stopped, terminal: false, status: "RUNNING" };
  if (!reportHasActiveTurn(report)) {
    const state = statusValueOf(report);
    if (TERMINAL_STATUSES.has(state)) {
      return { stopped, terminal: true, status: mapLifecycleStatus(state) };
    }
    return {
      stopped: false,
      terminal: true,
      status: "FINISHED",
      reason: "no cancellable run id",
    };
  }
  return { stopped, terminal: false, status: "RUNNING" };
}

function modelsFromResponse(response) {
  if (Array.isArray(response)) return response;
  if (response && typeof response === "object") {
    for (const key of ["models", "data", "items"]) {
      if (Array.isArray(response[key])) return response[key];
    }
  }
  return [];
}

function pickListedModel(response) {
  let fallback = "";
  for (const model of modelsFromResponse(response)) {
    if (!model || typeof model !== "object") continue;
    if (model.provider !== undefined && model.provider !== PROVIDER) continue;
    const id =
      typeof model.id === "string"
        ? model.id.trim()
        : typeof model.slug === "string"
          ? model.slug.trim()
          : typeof model.name === "string"
            ? model.name.trim()
            : "";
    if (!id) continue;
    if (model.provider === PROVIDER) return id;
    if (fallback === "") fallback = id;
  }
  return fallback;
}

function isModelPlaceholder(value) {
  return MODEL_PLACEHOLDERS.has(value.trim().toLowerCase());
}

function configuredModel(payload) {
  const explicit = typeof payload?.model === "string" ? payload.model.trim() : "";
  if (explicit !== "" && !isModelPlaceholder(explicit)) return explicit;
  const envModel =
    typeof process.env.III_CHATGPT_DEFAULT_MODEL === "string"
      ? process.env.III_CHATGPT_DEFAULT_MODEL.trim()
      : "";
  if (envModel !== "" && !isModelPlaceholder(envModel)) return envModel;
  return "";
}

async function resolveModel(payload, iii) {
  const direct = configuredModel(payload);
  if (direct !== "") return direct;
  let response;
  try {
    response = await iii.call({
      function_id: "router::models::list",
      payload: { provider: PROVIDER },
    });
  } catch (err) {
    throw new Error(`Could not list models for provider ${PROVIDER}: ${errorMessage(err)}`);
  }
  const model = pickListedModel(response);
  if (model === "") {
    throw new Error(
      `No models found for provider ${PROVIDER}. Complete the official OpenAI SIWC login and retry.`,
    );
  }
  return model;
}

function validateProvider(value) {
  if (value === undefined || value === null || String(value).trim() === "") return PROVIDER;
  const provider = String(value).trim();
  if (provider !== PROVIDER) {
    throw new Error(`Unsupported provider "${provider}". Only ${PROVIDER} is allowed.`);
  }
  return PROVIDER;
}

function buildSendPayload({ sessionId, userText, model, systemPrompt }) {
  const options = { functions: { allow: [] } };
  if (typeof systemPrompt === "string" && systemPrompt.trim() !== "") {
    options.system_prompt = systemPrompt;
  }
  return {
    session_id: sessionId,
    message: userText,
    provider: PROVIDER,
    model,
    options,
  };
}

function completionResult(sessionId, tracker, completion) {
  const status = normalizeTurnStatus(completion?.status);
  const stopReason = status === "cancelled" ? "aborted" : status === "failed" ? "error" : "end";
  return {
    session_id: sessionId,
    turn_id: tracker?.turnId ?? completion?.turnId ?? null,
    status: mapLifecycleStatus(status),
    stop_reason: stopReason,
    result: tracker?.lastAssistantText ?? "",
  };
}

function errorResult(sessionId, message, turnId = null) {
  return {
    session_id: sessionId,
    turn_id: turnId,
    status: "FAILED",
    stop_reason: "error",
    result: errorMessage(message),
  };
}

function findTrackerForEvent(observed, activeTurns) {
  const data = unwrapObserved(observed);
  if (typeof data.session_id !== "string") return null;
  return activeTurns.get(data.session_id) ?? null;
}

async function runTurn(payload, iii, activeTurns, voidAction) {
  const sessionId = typeof payload?.session_id === "string" ? payload.session_id.trim() : "";
  if (sessionId === "") return errorResult("", "session_id is required");
  if (activeTurns.has(sessionId)) {
    return errorResult(sessionId, "A turn is already running for this session");
  }
  try {
    validateProvider(payload?.provider);
  } catch (err) {
    return errorResult(sessionId, errorMessage(err));
  }
  const userText = extractUserText(payload?.messages);
  if (userText.trim() === "") {
    return errorResult(sessionId, "No user message text in the current ACP turn");
  }

  const timeoutRaw = Number(payload?.timeout_ms);
  const timeoutMs = Number.isFinite(timeoutRaw) && timeoutRaw > 0 ? timeoutRaw : DEFAULT_TIMEOUT_MS;

  let settleCompletion;
  let settled = false;
  const completionDone = new Promise((resolve) => {
    settleCompletion = (completion) => {
      if (settled) return;
      settled = true;
      resolve(completion);
    };
  });
  let sendTurnId = null;
  let tracker;

  tracker = createTurnTracker(sessionId, {
    emit: (frame) => {
      tracker.emitChain = tracker.emitChain
        .then(() =>
          iii.call({
            function_id: "harness_acp::on-agent-event",
            payload: frame,
            action: voidAction,
          }),
        )
        .catch((err) => {
          console.error("[harness-acp-bridge] event emit failed:", errorMessage(err));
        });
    },
    onComplete: (completion) => {
      if (sendTurnId === null) return;
      if (completion.turnId !== null && String(completion.turnId) !== sendTurnId) return;
      settleCompletion(completion);
    },
  });
  activeTurns.set(sessionId, tracker);

  let timer;
  try {
    let model;
    try {
      model = await resolveModel(payload, iii);
    } catch (err) {
      return errorResult(sessionId, errorMessage(err), tracker.turnId);
    }
    const sendPayload = buildSendPayload({
      sessionId,
      userText,
      model,
      systemPrompt: payload?.system_prompt,
    });

    let sendResponse;
    try {
      sendResponse = await iii.call({ function_id: "harness::send", payload: sendPayload });
    } catch (err) {
      return errorResult(sessionId, errorMessage(err), tracker.turnId);
    }
    const returnedTurnId = sendResponse?.turn_id ?? sendResponse?.turnId ?? null;
    if (returnedTurnId === null || returnedTurnId === undefined || String(returnedTurnId).trim() === "") {
      return errorResult(sessionId, "harness::send did not return a turn_id", tracker.turnId);
    }
    sendTurnId = String(returnedTurnId).trim();
    setTrackerTurnId(tracker, sendTurnId);

    const early = tracker.completion;
    if (early) {
      if (early.turnId === null || String(early.turnId) === sendTurnId) {
        settleCompletion(early);
      } else {
        tracker.completion = null;
      }
    }

    const timeoutPromise = new Promise((resolve) => {
      timer = setTimeout(() => resolve(TIMEOUT), timeoutMs);
    });
    const outcome = await Promise.race([completionDone, timeoutPromise]);
    if (outcome === TIMEOUT) {
      try {
        await iii.call({
          function_id: "harness::stop",
          payload: { session_id: sessionId, quiet_deadlines: true },
        });
      } catch {
        // Best-effort stop on timeout; the error result below is authoritative.
      }
      await tracker.emitChain;
      return errorResult(
        sessionId,
        `Timed out waiting for harness turn after ${timeoutMs} ms`,
        tracker.turnId,
      );
    }
    await tracker.emitChain;
    return completionResult(sessionId, tracker, outcome);
  } finally {
    clearTimeout(timer);
    activeTurns.delete(sessionId);
  }
}

async function stopTurn(payload, iii) {
  const sessionId = typeof payload?.session_id === "string" ? payload.session_id.trim() : "";
  if (sessionId === "") return { stopped: false, terminal: false, status: "RUNNING" };
  let stopResponse = null;
  let statusResponse = null;
  try {
    stopResponse = await iii.call({
      function_id: "harness::stop",
      payload: { session_id: sessionId, quiet_deadlines: true },
    });
  } catch (err) {
    console.error("[harness-acp-bridge] harness::stop failed:", errorMessage(err));
  }
  try {
    statusResponse = await iii.call({
      function_id: "harness::status",
      payload: { session_id: sessionId },
    });
  } catch (err) {
    console.error("[harness-acp-bridge] harness::status failed:", errorMessage(err));
  }
  return buildStopResult(stopResponse, statusResponse);
}

async function main(argv) {
  if (argv.length === 1 && argv[0] === "--selfcheck") {
    await runSelfcheck();
    console.log("selfcheck ok");
    return 0;
  }
  if (argv.length > 0) {
    console.error("Usage: node harness-acp-bridge.mjs [--selfcheck]");
    return 2;
  }
  await runWorker();
  return 0;
}

async function runWorker() {
  const { CallAction, ObserveRejection, registerWorker } = await import("iii-sdk");
  const iii = registerWorker(ENGINE_URL, {
    workerName: "harness-acp-bridge",
    workerDescription: "Native harness external-brain bridge for iii-acp (0.1.0)",
  });
  const activeTurns = new Map();
  const voidAction = CallAction.Void();

  const eventFeed = iii.registerFunction(
    "harness_acp::on-agent-event",
    (frame) => frame,
    {
      description: "Private AgentEvent feed consumed by iii-acp",
      private: true,
      args_format: {
        type: "object",
        required: ["session_id"],
        properties: { session_id: { type: "string", minLength: 1 } },
        additionalProperties: false,
      },
    },
  );
  eventFeed.onObserverAdded((obs) => {
    if (typeof obs?.args?.session_id !== "string" || obs.args.session_id.length === 0) {
      throw new ObserveRejection("INVALID_ARGS", "session_id is required");
    }
  });
  eventFeed.onObservationMatch({
    observer: (obs) => obs.args.session_id,
    call: (call) => call.input.session_id,
  });

  iii.registerFunction(
    "harness_acp::__on_session_msg_added",
    (observed) => {
      const tracker = findTrackerForEvent(observed, activeTurns);
      if (tracker) handleSessionMessageEvent(tracker, observed);
    },
    { description: "Internal observer target for session::on-message-added" },
  );
  iii.registerFunction(
    "harness_acp::__on_session_msg_updated",
    (observed) => {
      const tracker = findTrackerForEvent(observed, activeTurns);
      if (tracker) handleSessionMessageEvent(tracker, observed);
    },
    { description: "Internal observer target for session::on-message-updated" },
  );
  iii.registerFunction(
    "harness_acp::__on_turn_completed",
    (observed) => {
      const tracker = findTrackerForEvent(observed, activeTurns);
      if (tracker) handleTurnCompletedEvent(tracker, observed);
    },
    { description: "Internal observer target for harness::on-turn-completed" },
  );

  iii.observe("session::on-message-added", "harness_acp::__on_session_msg_added");
  iii.observe("session::on-message-updated", "harness_acp::__on_session_msg_updated");
  iii.observe("harness::on-turn-completed", "harness_acp::__on_turn_completed");

  iii.registerFunction(
    "harness_acp::run",
    async (payload) => runTurn(payload, iii, activeTurns, voidAction),
    { description: "Run one ACP prompt turn through the native harness" },
  );
  iii.registerFunction(
    "harness_acp::stop",
    async (payload) => stopTurn(payload, iii),
    { description: "Stop an active native harness turn and report terminal state" },
  );
}

async function runSelfcheck() {
  assertSelfcheck(ENGINE_URL === "ws://127.0.0.1:49134", "fixed engine URL");
  assertSelfcheck(PROVIDER === "openai-siwc", "fixed provider");
  const routerCalls = [];
  const stubIii = {
    call: async (request) => {
      routerCalls.push(request);
      return { models: [{ provider: PROVIDER, id: "gpt-5.2" }] };
    },
  };
  assertSelfcheck(configuredModel({ model: "default" }) === "", "default model placeholder ignored");
  assertSelfcheck(
    configuredModel({ model: "acp-default" }) === "",
    "acp-default model placeholder ignored",
  );
  assertSelfcheck(
    configuredModel({ model: " default " }) === "",
    "padded default model placeholder ignored",
  );
  assertSelfcheck(
    (await resolveModel({ model: "default" }, stubIii)) === "gpt-5.2",
    "default placeholder uses router discovery",
  );
  assertSelfcheck(
    (await resolveModel({ model: "acp-default" }, stubIii)) === "gpt-5.2",
    "acp-default placeholder uses router discovery",
  );
  assertSelfcheck(
    (await resolveModel({ model: "gpt-5.4" }, stubIii)) === "gpt-5.4",
    "explicit real model bypasses router discovery",
  );
  assertSelfcheck(
    routerCalls.length === 2 &&
      routerCalls.every(
        (request) =>
          request.function_id === "router::models::list" && request.payload.provider === PROVIDER,
      ),
    "placeholder models call router::models::list",
  );
  assertSelfcheck(
    extractUserText([
      { role: "assistant", content: [{ type: "text", text: "ignored" }] },
      { role: "user", content: [{ type: "text", text: "Hello" }, { type: "text", text: "world" }] },
    ]) === "Hello\nworld",
    "current-turn user text joins text blocks",
  );
  assertSelfcheck(configuredModel({ model: " explicit-model " }) === "explicit-model", "explicit model wins");
  assertSelfcheck(
    pickListedModel({
      models: [
        { provider: "other", id: "paid-model" },
        { provider: "openai-siwc", id: "gpt-5.2" },
      ],
    }) === "gpt-5.2",
    "model discovery picks openai-siwc only",
  );
  assertSelfcheck(pickListedModel({ models: [] }) === "", "empty model list");
  assertSelfcheck(
    JSON.stringify(
      buildSendPayload({ sessionId: "s", userText: "u", model: "m", systemPrompt: "sys" }).options,
    ) === JSON.stringify({ functions: { allow: [] }, system_prompt: "sys" }),
    "send payload keeps empty functions allowlist",
  );

  const frames = [];
  let completed = null;
  const tracker = createTurnTracker("sess-1", {
    emit: (frame) => frames.push(frame),
    onComplete: (completion) => {
      completed = completion;
    },
  });

  handleSessionMessageEvent(tracker, {
    input: {
      session_id: "sess-1",
      entry_id: "a1",
      revision: 1,
      origin: { turn_id: "turn-1" },
      message: {
        role: "assistant",
        content: [
          { type: "thinking", text: "Plan", thinking: "ignored" },
          { type: "text", text: "Hel" },
          { type: "function_call", id: "call-1", function_id: "echo", arguments: { value: "x" } },
        ],
      },
    },
  });
  handleSessionMessageEvent(tracker, {
    input: {
      session_id: "sess-1",
      entry_id: "a1",
      revision: 0,
      origin: { turn_id: "turn-1" },
      message: { role: "assistant", content: [{ type: "text", text: "H" }] },
    },
  });
  handleSessionMessageEvent(tracker, {
    input: {
      session_id: "sess-1",
      entry_id: "a1",
      revision: 2,
      origin: { turn_id: "turn-1" },
      message: {
        role: "assistant",
        content: [
          { type: "thinking", thinking: "Plan more" },
          { type: "text", text: "Hello" },
        ],
      },
    },
  });
  handleSessionMessageEvent(tracker, {
    input: {
      session_id: "sess-1",
      entry_id: "r1",
      revision: 0,
      origin: { turn_id: "turn-1" },
      message: {
        role: "function_result",
        function_call_id: "call-1",
        content: [{ type: "text", text: "ok" }],
        is_error: false,
      },
    },
  });
  handleTurnCompletedEvent(tracker, {
    input: { session_id: "sess-1", turn_id: "turn-1", terminal: false, status: "completed" },
  });
  assertSelfcheck(completed === null, "non-terminal completion ignored");
  handleTurnCompletedEvent(tracker, {
    input: { session_id: "sess-1", turn_id: "turn-1", terminal: true, status: "completed" },
  });
  assertSelfcheck(
    completed && completed.turnId === "turn-1" && completed.status === "completed",
    "early terminal completion captured",
  );
  setTrackerTurnId(tracker, "turn-1");

  assertSelfcheck(frames.length === 6, `frame count (got ${frames.length})`);
  assertSelfcheck(
    frames.map((frame) => frame.seq).join(",") === "0,1,2,3,4,5",
    "monotonic seq numbering",
  );
  assertSelfcheck(
    frames.every(
      (frame) =>
        frame.session_id === "sess-1" &&
        frame.epoch === "turn-1" &&
        frame.source === "harness_acp" &&
        frame.event_id ===
          `sess-1-turn-1-${String(frame.seq).padStart(6, "0")}`,
    ),
    "frame metadata and stable event_id",
  );
  assertSelfcheck(
    frames[0].event.llm_event.type === "thinking_delta" &&
      frames[0].event.llm_event.delta === "Plan",
    "initial thinking delta",
  );
  assertSelfcheck(
    frames[1].event.llm_event.type === "text_delta" && frames[1].event.llm_event.delta === "Hel",
    "initial text delta",
  );
  assertSelfcheck(
    frames[2].event.type === "function_execution_start" &&
      frames[2].event.function_call_id === "call-1" &&
      frames[2].event.function_id === "echo" &&
      frames[2].event.args.value === "x",
    "function start frame",
  );
  assertSelfcheck(
    frames[3].event.llm_event.delta === " more" && frames[4].event.llm_event.delta === "lo",
    "revision-ordered deltas",
  );
  assertSelfcheck(
    frames[2].event.type === "function_execution_start" &&
      tracker.startedCalls.size === 1 &&
      frames[5].event.type === "function_execution_end" &&
      frames[5].event.function_call_id === "call-1" &&
      frames[5].event.result === "ok" &&
      frames[5].event.is_error === false,
    "function result frame",
  );
  assertSelfcheck(
    completionResult("sess-1", tracker, { status: "completed" }).turn_id === "turn-1" &&
      completionResult("sess-1", tracker, { status: "completed" }).status === "FINISHED" &&
      completionResult("sess-1", tracker, { status: "completed" }).stop_reason === "end" &&
      completionResult("sess-1", tracker, { status: "completed" }).result === "Hello",
    "completed run result shape",
  );
  assertSelfcheck(
    completionResult("sess-1", tracker, { status: "cancelled" }).status === "CANCELLED" &&
      completionResult("sess-1", tracker, { status: "cancelled" }).stop_reason === "aborted" &&
      completionResult("sess-1", tracker, { status: "failed" }).status === "FAILED" &&
      completionResult("sess-1", tracker, { status: "failed" }).stop_reason === "error",
    "cancelled and failed run result mapping",
  );
  assertSelfcheck(
    errorResult("sess-1", "Timed out waiting for harness turn", "turn-1").status === "FAILED" &&
      errorResult("sess-1", "Timed out waiting for harness turn", "turn-1").stop_reason === "error",
    "timeout/error result mapping",
  );

  const buffered = [];
  const bufferedTracker = createTurnTracker("sess-2", {
    emit: (frame) => buffered.push(frame),
  });
  handleSessionMessageEvent(bufferedTracker, {
    input: {
      session_id: "sess-2",
      entry_id: "a1",
      revision: 0,
      message: { role: "assistant", content: [{ type: "text", text: "Hi" }] },
    },
  });
  assertSelfcheck(buffered.length === 0, "early frame buffered before turn id");
  setTrackerTurnId(bufferedTracker, "turn-2");
  assertSelfcheck(
    buffered.length === 1 &&
      buffered[0].seq === 0 &&
      buffered[0].epoch === "turn-2" &&
      buffered[0].event_id === "sess-2-turn-2-000000",
    "early frame flushed once turn id known",
  );

  const staleTracker = createTurnTracker("sess-3");
  setTrackerTurnId(staleTracker, "turn-good");
  handleTurnCompletedEvent(staleTracker, {
    input: { session_id: "sess-3", turn_id: "turn-stale", terminal: true, status: "failed" },
  });
  assertSelfcheck(staleTracker.completion === null, "mismatched turn completion ignored");
  handleTurnCompletedEvent(staleTracker, {
    input: { session_id: "sess-3", turn_id: "turn-good", terminal: true, status: "completed" },
  });
  assertSelfcheck(
    staleTracker.completion && staleTracker.completion.turnId === "turn-good",
    "matching completion accepted",
  );

  assertSelfcheck(
    JSON.stringify(buildStopResult({ stopping: true }, { status: "cancelled" })) ===
      JSON.stringify({ stopped: true, terminal: true, status: "CANCELLED" }),
    "stop accepted and terminal",
  );
  assertSelfcheck(
    JSON.stringify(buildStopResult({ stopping: true }, { status: "running" })) ===
      JSON.stringify({ stopped: true, terminal: false, status: "RUNNING" }),
    "stop accepted and pending",
  );
  const noActive = buildStopResult({ stopping: false }, { status: "idle" });
  assertSelfcheck(
    noActive.stopped === false &&
      noActive.terminal === true &&
      noActive.status === "FINISHED" &&
      noActive.reason === "no cancellable run id",
    "stop with no active turn",
  );
  const terminalTurn = buildStopResult({ stopping: false }, { status_report: { status: "completed" } });
  assertSelfcheck(
    terminalTurn.terminal === true && terminalTurn.status === "FINISHED",
    "stop terminal status report",
  );
}

try {
  const exitCode = await main(process.argv.slice(2));
  if (exitCode) process.exitCode = exitCode;
} catch (err) {
  console.error(`error: ${errorMessage(err)}`);
  process.exitCode = 1;
}
