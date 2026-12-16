// Strict official OpenAI SIWC Responses wire mapper and SSE frame translator.
// Pure ESM, Node.js v22 built-ins only. Zero network I/O, zero secret reads.
//
// Run --selfcheck for offline contract checks (no network, no engine, no secrets).

import { pathToFileURL } from "node:url";

export const SIWC_RESPONSES_URL = "https://api.openai.com/v1/responses";
export const SIWC_MODELS_URL = "https://api.openai.com/v1/models";

export const FORBIDDEN_RESPONSE_FIELDS = Object.freeze(
  new Set([
    "background",
    "conversation",
    "max_output_tokens",
    "max_tool_calls",
    "metadata",
    "moderation",
    "multi_agent",
    "prompt",
    "prompt_cache_retention",
    "safety_identifier",
    "temperature",
    "top_logprobs",
    "top_p",
    "truncation",
    "user",
    "previous_response_id",
  ]),
);

export const ALLOWED_RESPONSE_FIELDS = Object.freeze(
  new Set([
    "model",
    "input",
    "instructions",
    "tools",
    "reasoning",
    "text",
    "prompt_cache_key",
    "stream",
    "store",
  ]),
);

const THINKING_LEVELS = Object.freeze(
  new Set(["low", "medium", "high", "xhigh"]),
);

export class SiwcResponsesError extends Error {
  constructor(message) {
    super(message);
    this.name = "SiwcResponsesError";
  }
}

function cloneJson(value) {
  if (value === undefined) return undefined;
  try {
    return JSON.parse(JSON.stringify(value));
  } catch {
    return value;
  }
}

function safeJsonStringify(value) {
  if (typeof value === "string") return value;
  try {
    const out = JSON.stringify(value);
    return typeof out === "string" ? out : "";
  } catch {
    return "";
  }
}

function sanitizeErrorText(raw, fallback) {
  let text = typeof raw === "string" ? raw : "";
  text = text.replace(/Bearer\s+[A-Za-z0-9._~+/=-]+/gi, "[redacted]");
  text = text.replace(/\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g, "[redacted]");
  text = text.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, " ");
  text = text.replace(/\s+/g, " ").trim();
  if (!text) return fallback;
  return text.slice(0, 500);
}

// ---------------------------------------------------------------------------
// Tool name mapping
// ---------------------------------------------------------------------------

export function encodeToolName(fnId) {
  if (typeof fnId !== "string" || !fnId) {
    throw new SiwcResponsesError("tool name is required");
  }
  return fnId.replace(/::/g, "__");
}

export function decodeToolName(wireName, toolNameMap) {
  if (typeof wireName !== "string") return "";
  if (toolNameMap instanceof Map && toolNameMap.has(wireName)) {
    return toolNameMap.get(wireName);
  }
  if (
    toolNameMap &&
    typeof toolNameMap === "object" &&
    Object.prototype.hasOwnProperty.call(toolNameMap, wireName)
  ) {
    return toolNameMap[wireName];
  }
  return wireName.replace(/__/g, "::");
}

function toolOriginalName(tool) {
  if (!tool || typeof tool !== "object") return "";
  const fn =
    tool.function && typeof tool.function === "object" ? tool.function : null;
  const candidates = [
    tool.name,
    tool.id,
    tool.function_id,
    tool.functionId,
    fn?.name,
  ];
  for (const candidate of candidates) {
    if (typeof candidate === "string" && candidate) return candidate;
  }
  return "";
}

function buildToolWirePairs(tools) {
  const pairs = [];
  const used = new Set();
  if (!Array.isArray(tools)) return pairs;
  for (const tool of tools) {
    const original = toolOriginalName(tool);
    if (!original) continue;
    const base = encodeToolName(original);
    let wire = base;
    let suffix = 2;
    while (used.has(wire)) {
      wire = `${base}_${suffix}`;
      suffix += 1;
    }
    used.add(wire);
    pairs.push({ tool, original, wire });
  }
  return pairs;
}

export function buildToolNameMap(tools) {
  const map = new Map();
  for (const pair of buildToolWirePairs(tools)) {
    map.set(pair.wire, pair.original);
  }
  return map;
}

function toolWireByOriginal(pairs) {
  const map = new Map();
  for (const pair of pairs) {
    if (!map.has(pair.original)) map.set(pair.original, pair.wire);
  }
  return map;
}

function wireNameForOriginal(name, wireByOriginal) {
  if (wireByOriginal instanceof Map && wireByOriginal.has(name)) {
    return wireByOriginal.get(name);
  }
  return encodeToolName(name);
}

// ---------------------------------------------------------------------------
// Message normalization and displaced function_result reordering
// ---------------------------------------------------------------------------

function normalizeRole(message) {
  if (message === null || message === undefined) return "";
  if (typeof message === "string") return "user";
  if (typeof message !== "object") return "";
  const raw = message.role ?? message.type ?? "";
  return String(raw).toLowerCase();
}

function messageContent(message) {
  if (typeof message === "string") return message;
  if (!message || typeof message !== "object") return "";
  if (message.content !== undefined) return message.content;
  if (message.parts !== undefined) return message.parts;
  if (message.text !== undefined) return message.text;
  if (typeof message.message === "string") return message.message;
  return "";
}

function toBlocks(content) {
  if (content === undefined || content === null) return [];
  if (typeof content === "string") return [{ type: "text", text: content }];
  if (Array.isArray(content)) return content;
  if (typeof content === "object") return [content];
  return [{ type: "text", text: String(content) }];
}

function blockCallId(block) {
  if (!block || typeof block !== "object") return "";
  const fn =
    block.function && typeof block.function === "object" ? block.function : null;
  const raw =
    block.call_id ??
    block.id ??
    block.tool_call_id ??
    block.toolCallId ??
    block.callId ??
    fn?.call_id ??
    fn?.id;
  return raw === undefined || raw === null ? "" : String(raw);
}

function isFunctionResultMessage(message) {
  if (!message || typeof message !== "object") return false;
  const role = normalizeRole(message);
  if (
    role !== "function_result" &&
    role !== "tool" &&
    role !== "tool_result" &&
    role !== "function"
  ) {
    return false;
  }
  const raw =
    message.call_id ??
    message.tool_call_id ??
    message.toolCallId ??
    message.callId ??
    message.function_call_id ??
    message.id;
  return raw !== undefined && raw !== null && String(raw).length > 0;
}

function functionResultCallId(message) {
  if (!message || typeof message !== "object") return "";
  const raw =
    message.call_id ??
    message.tool_call_id ??
    message.toolCallId ??
    message.callId ??
    message.function_call_id ??
    message.id;
  return raw === undefined || raw === null ? "" : String(raw);
}

function isAssistantMessage(message) {
  const role = normalizeRole(message);
  return role === "assistant" || role === "model" || role === "ai";
}

function assistantCallIds(message) {
  if (!message || typeof message !== "object") return [];
  const ids = [];
  for (const block of toBlocks(messageContent(message))) {
    if (!block || typeof block !== "object") continue;
    const type = String(block.type ?? "").toLowerCase();
    const hasFunctionId =
      (typeof block.function_id === "string" && block.function_id.length > 0) ||
      (typeof block.functionId === "string" && block.functionId.length > 0);
    if (
      type === "function_call" ||
      type === "tool_call" ||
      type === "tool_use" ||
      type === "function" ||
      hasFunctionId
    ) {
      const id = blockCallId(block);
      if (id) ids.push(id);
    }
  }
  const extra =
    message.tool_calls ??
    message.function_calls ??
    message.toolCalls ??
    message.functionCalls;
  if (Array.isArray(extra)) {
    for (const call of extra) {
      if (!call || typeof call !== "object") continue;
      const id = blockCallId(call);
      if (id) ids.push(id);
    }
  }
  return ids;
}

// Port of llm-router/src/types/messages.rs::reorder_displaced_results.
// Function result messages are moved immediately after the assistant message
// that emitted their matching function_call, preserving their relative order.
export function reorderDisplacedResults(messages) {
  if (!Array.isArray(messages)) return [];
  const list = messages.slice();
  const resultsByCallId = new Map();
  for (let i = 0; i < list.length; i += 1) {
    if (!isFunctionResultMessage(list[i])) continue;
    const callId = functionResultCallId(list[i]);
    if (!callId) continue;
    if (!resultsByCallId.has(callId)) resultsByCallId.set(callId, []);
    resultsByCallId.get(callId).push(i);
  }

  const consumed = new Array(list.length).fill(false);
  const ordered = [];
  for (let i = 0; i < list.length; i += 1) {
    if (consumed[i]) continue;
    consumed[i] = true;
    ordered.push(list[i]);
    if (!isAssistantMessage(list[i])) continue;
    const callIds = assistantCallIds(list[i]);
    if (callIds.length === 0) continue;
    const wanted = new Set(callIds);
    const candidates = [];
    for (const callId of wanted) {
      const indices = resultsByCallId.get(callId);
      if (!indices) continue;
      for (const index of indices) {
        if (!consumed[index] && index > i) candidates.push(index);
      }
    }
    candidates.sort((a, b) => a - b);
    for (const index of candidates) {
      if (consumed[index]) continue;
      consumed[index] = true;
      ordered.push(list[index]);
    }
  }
  return ordered;
}

// ---------------------------------------------------------------------------
// Request body mapping
// ---------------------------------------------------------------------------

function imageUrlFromBlock(block) {
  if (!block || typeof block !== "object") return null;
  let value =
    block.image_url ?? block.url ?? block.image ?? block.source?.url ?? null;
  if (value && typeof value === "object") {
    value = value.url ?? value.image_url ?? null;
  }
  if (typeof value === "string" && value) return value;
  const data = block.data ?? block.base64 ?? block.source?.data;
  if (typeof data === "string" && data) {
    if (data.startsWith("data:")) return data;
    const media =
      block.media_type ??
      block.mime_type ??
      block.mimeType ??
      block.source?.media_type ??
      "image/png";
    return `data:${media};base64,${data}`;
  }
  return null;
}

function mapUserParts(content) {
  const parts = [];
  for (const block of toBlocks(content)) {
    if (typeof block === "string") {
      if (block) parts.push({ type: "input_text", text: block });
      continue;
    }
    if (!block || typeof block !== "object") continue;
    const type = String(block.type ?? "").toLowerCase();
    if (type === "text" || type === "input_text" || type === "output_text") {
      const text = block.text ?? block.content ?? "";
      if (typeof text === "string" && text) {
        parts.push({ type: "input_text", text });
      }
      continue;
    }
    if (
      type === "image" ||
      type === "input_image" ||
      type === "image_url"
    ) {
      const imageUrl = imageUrlFromBlock(block);
      if (!imageUrl) continue;
      const part = { type: "input_image", image_url: imageUrl };
      if (
        typeof block.detail === "string" &&
        ["low", "high", "auto"].includes(block.detail)
      ) {
        part.detail = block.detail;
      }
      parts.push(part);
      continue;
    }
    if (typeof block.text === "string" && block.text) {
      parts.push({ type: "input_text", text: block.text });
    }
  }
  return parts;
}

function collectPlainText(content) {
  const chunks = [];
  for (const block of toBlocks(content)) {
    if (typeof block === "string") {
      if (block) chunks.push(block);
      continue;
    }
    if (!block || typeof block !== "object") continue;
    const type = String(block.type ?? "").toLowerCase();
    if (
      type === "text" ||
      type === "input_text" ||
      type === "output_text" ||
      type === "summary_text"
    ) {
      const text = block.text ?? block.content ?? "";
      if (typeof text === "string" && text) chunks.push(text);
    }
  }
  return chunks.join("\n");
}

function mapAssistantMessage(message, input, wireByOriginal) {
  if (!message || typeof message !== "object") return;
  const textParts = [];
  const calls = [];
  for (const block of toBlocks(messageContent(message))) {
    if (typeof block === "string") {
      if (block) textParts.push({ type: "output_text", text: block });
      continue;
    }
    if (!block || typeof block !== "object") continue;
    const type = String(block.type ?? "").toLowerCase();
    const hasFunctionId =
      (typeof block.function_id === "string" && block.function_id.length > 0) ||
      (typeof block.functionId === "string" && block.functionId.length > 0);
    if (
      type === "function_call" ||
      type === "tool_call" ||
      type === "tool_use" ||
      type === "function" ||
      hasFunctionId
    ) {
      calls.push(block);
      continue;
    }
    if (type === "thinking" || type === "redacted_thinking") continue;
    if (
      type === "text" ||
      type === "output_text" ||
      type === "input_text" ||
      typeof block.text === "string"
    ) {
      const text = block.text ?? block.content ?? "";
      if (typeof text === "string" && text) {
        textParts.push({ type: "output_text", text });
      }
    }
  }
  const extra =
    message.tool_calls ??
    message.function_calls ??
    message.toolCalls ??
    message.functionCalls;
  if (Array.isArray(extra)) {
    for (const call of extra) {
      if (call && typeof call === "object") calls.push(call);
    }
  }

  if (textParts.length > 0) {
    input.push({ type: "message", role: "assistant", content: textParts });
  }

  for (const call of calls) {
    const fn =
      call.function && typeof call.function === "object" ? call.function : null;
    const callId = blockCallId(call);
    const name =
      call.function_id ??
      call.functionId ??
      call.name ??
      fn?.name ??
      "";
    if (typeof name !== "string" || !name) continue;
    const rawArgs =
      call.arguments ??
      call.input ??
      call.args ??
      call.parameters ??
      fn?.arguments ??
      {};
    const argsString =
      typeof rawArgs === "string" ? rawArgs : safeJsonStringify(rawArgs ?? {});
    const item = {
      type: "function_call",
      call_id: callId,
      name: wireNameForOriginal(name, wireByOriginal),
      arguments: argsString,
    };
    input.push(item);
  }
}

function mapFunctionResult(message, input) {
  if (!message || typeof message !== "object") return false;
  const callId = functionResultCallId(message);
  if (!callId) return false;
  const raw =
    message.content ?? message.output ?? message.result ?? message.value;
  let output;
  if (typeof raw === "string") {
    output = raw;
  } else if (raw === undefined) {
    output = "";
  } else {
    output = safeJsonStringify(raw);
  }
  input.push({
    type: "function_call_output",
    call_id: callId,
    output,
  });
  return true;
}

function mapCustomMessage(message, input, extraSystemTexts, wireByOriginal) {
  if (!message || typeof message !== "object") return;
  const rawItems = Array.isArray(message.items)
    ? message.items
    : message.item !== undefined
      ? [message.item]
      : null;
  if (rawItems) {
    for (const item of rawItems) {
      if (!item || typeof item !== "object" || Array.isArray(item)) continue;
      if (item.role === "system") {
        const text = collectPlainText(item.content);
        if (text) extraSystemTexts.push(text);
        continue;
      }
      if (item.type === "function_call" && typeof item.name === "string") {
        input.push({ ...item, name: wireNameForOriginal(item.name, wireByOriginal) });
        continue;
      }
      input.push({ ...item });
    }
    return;
  }
  const content =
    message.content ?? message.value ?? message.parts ?? message.output ?? message.text;
  const target = String(
    message.target_role ?? message.targetRole ?? message.role_name ?? "user",
  ).toLowerCase();
  if (target === "system") {
    const text = collectPlainText(content);
    if (text) extraSystemTexts.push(text);
    return;
  }
  if (target === "assistant") {
    mapAssistantMessage({ ...message, content }, input, wireByOriginal);
    return;
  }
  const parts = mapUserParts(content);
  if (parts.length === 0) return;
  const role = target === "developer" ? "developer" : "user";
  input.push({ type: "message", role, content: parts });
}

function systemSectionText(section) {
  if (typeof section === "string") return section;
  if (!section || typeof section !== "object") return "";
  if (typeof section.text === "string") return section.text;
  if (typeof section.content === "string") return section.content;
  if (typeof section.body === "string") return section.body;
  return collectPlainText(section.content);
}

function buildInstructions(streamInput, extraSystemTexts) {
  let base = "";
  if (
    typeof streamInput.system_prompt === "string" &&
    streamInput.system_prompt.trim()
  ) {
    base = streamInput.system_prompt;
  } else if (Array.isArray(streamInput.system_sections)) {
    base = streamInput.system_sections
      .map(systemSectionText)
      .filter((text) => typeof text === "string" && text.trim())
      .join("\n\n");
  }
  const chunks = [];
  if (base && base.trim()) chunks.push(base);
  for (const text of extraSystemTexts) {
    if (typeof text === "string" && text.trim()) chunks.push(text);
  }
  return chunks.length > 0 ? chunks.join("\n\n") : null;
}

function mapThinkingLevel(level) {
  if (typeof level !== "string") return null;
  const normalized = level.toLowerCase();
  if (!THINKING_LEVELS.has(normalized)) return null;
  return { effort: normalized };
}

function sanitizeJsonSchemaFormat(source) {
  if (!source || typeof source !== "object") return null;
  const nested =
    source.json_schema && typeof source.json_schema === "object"
      ? source.json_schema
      : source;
  const schema = nested.schema ?? nested.parameters ?? source.schema;
  if (!schema || typeof schema !== "object") return null;
  const name =
    typeof nested.name === "string" && nested.name
      ? nested.name
      : typeof source.name === "string" && source.name
        ? source.name
        : "response";
  const format = { type: "json_schema", name, schema };
  const strict =
    typeof nested.strict === "boolean"
      ? nested.strict
      : typeof source.strict === "boolean"
        ? source.strict
        : undefined;
  if (strict !== undefined) format.strict = strict;
  const description =
    typeof nested.description === "string"
      ? nested.description
      : typeof source.description === "string"
        ? source.description
        : "";
  if (description) format.description = description;
  return format;
}

function mapResponseFormat(responseFormat) {
  if (!responseFormat) return null;
  if (typeof responseFormat === "string") {
    const type = responseFormat.toLowerCase();
    if (type === "text") return { format: { type: "text" } };
    if (type === "json" || type === "json_object" || type === "json-object") {
      return { format: { type: "json_object" } };
    }
    return null;
  }
  if (typeof responseFormat !== "object" || Array.isArray(responseFormat)) {
    return null;
  }
  if (
    responseFormat.format &&
    typeof responseFormat.format === "object" &&
    !responseFormat.type
  ) {
    return mapResponseFormat(responseFormat.format);
  }
  const type = String(responseFormat.type ?? "").toLowerCase();
  if (type === "json_schema" || type === "json-schema") {
    const format = sanitizeJsonSchemaFormat(responseFormat);
    return format ? { format } : null;
  }
  if (type === "json_object" || type === "json-object" || type === "json") {
    return { format: { type: "json_object" } };
  }
  if (type === "text") return { format: { type: "text" } };
  return null;
}

export function assertSiwcBodyCompliant(body) {
  if (!body || typeof body !== "object" || Array.isArray(body)) {
    throw new SiwcResponsesError("SIWC Responses body must be an object");
  }
  if (body.store !== false) {
    throw new SiwcResponsesError("SIWC Responses body requires store: false");
  }
  if (body.stream !== true) {
    throw new SiwcResponsesError("SIWC Responses body requires stream: true");
  }
  for (const key of Object.keys(body)) {
    if (FORBIDDEN_RESPONSE_FIELDS.has(key)) {
      throw new SiwcResponsesError(`forbidden SIWC Responses field: ${key}`);
    }
    if (!ALLOWED_RESPONSE_FIELDS.has(key)) {
      throw new SiwcResponsesError(`unsupported SIWC Responses field: ${key}`);
    }
  }
  if (!Array.isArray(body.input)) {
    throw new SiwcResponsesError("SIWC Responses body requires input array");
  }
  for (const item of body.input) {
    if (item && typeof item === "object" && item.role === "system") {
      throw new SiwcResponsesError(
        "SIWC Responses input must not contain role: system",
      );
    }
  }
  return body;
}

export function buildSiwcResponsesBody(streamInput) {
  if (!streamInput || typeof streamInput !== "object") {
    throw new SiwcResponsesError("stream input must be an object");
  }
  const model =
    typeof streamInput.model === "string" ? streamInput.model.trim() : "";
  if (!model) throw new SiwcResponsesError("model is required");

  const extraSystemTexts = [];
  const input = [];
  const orderedMessages = reorderDisplacedResults(
    Array.isArray(streamInput.messages) ? streamInput.messages : [],
  );
  const toolPairs = buildToolWirePairs(streamInput.tools);
  const wireByOriginal = toolWireByOriginal(toolPairs);

  for (const message of orderedMessages) {
    const role = normalizeRole(message);
    if (role === "user") {
      const parts = mapUserParts(messageContent(message));
      if (parts.length > 0) {
        input.push({ type: "message", role: "user", content: parts });
      }
    } else if (role === "developer") {
      const parts = mapUserParts(messageContent(message));
      if (parts.length > 0) {
        input.push({ type: "message", role: "developer", content: parts });
      }
    } else if (role === "system") {
      const text = collectPlainText(messageContent(message));
      if (text) extraSystemTexts.push(text);
    } else if (role === "assistant" || role === "model" || role === "ai") {
      mapAssistantMessage(message, input, wireByOriginal);
    } else if (
      role === "function_result" ||
      role === "tool" ||
      role === "tool_result" ||
      role === "function"
    ) {
      mapFunctionResult(message, input);
    } else if (role === "custom") {
      mapCustomMessage(message, input, extraSystemTexts, wireByOriginal);
    }
  }

  const body = {
    model,
    input,
    stream: true,
    store: false,
  };

  const instructions = buildInstructions(streamInput, extraSystemTexts);
  if (instructions) body.instructions = instructions;

  if (toolPairs.length > 0) {
    body.tools = toolPairs.map(({ tool, wire }) => {
      const fn =
        tool.function && typeof tool.function === "object"
          ? tool.function
          : null;
      const description =
        typeof tool.description === "string"
          ? tool.description
          : typeof fn?.description === "string"
            ? fn.description
            : "";
      const parameters =
        tool.parameters ??
        tool.input_schema ??
        fn?.parameters ??
        fn?.input_schema ??
        { type: "object", properties: {} };
      return {
        type: "function",
        name: wire,
        description,
        parameters,
        strict: false,
      };
    });
  }

  const reasoning = mapThinkingLevel(streamInput.thinking_level);
  if (reasoning) body.reasoning = reasoning;

  const text = mapResponseFormat(streamInput.response_format);
  if (text) body.text = text;

  if (typeof streamInput.session_id === "string" && streamInput.session_id) {
    body.prompt_cache_key = streamInput.session_id;
  }

  assertSiwcBodyCompliant(body);
  return body;
}

// ---------------------------------------------------------------------------
// SIWC catalog and HTTP error mapping
// ---------------------------------------------------------------------------

export function parseSiwcModelsCatalog(json, providerId = "openai-siwc") {
  let data = json;
  if (typeof json === "string") {
    try {
      data = JSON.parse(json);
    } catch {
      return [];
    }
  }
  if (!data || typeof data !== "object") return [];
  const entries = Array.isArray(data.models) ? data.models : [];
  const models = [];
  for (const entry of entries) {
    if (!entry || typeof entry !== "object") continue;
    if (typeof entry.slug !== "string" || !entry.slug) continue;
    if (entry.visibility !== undefined && entry.visibility !== "list") {
      continue;
    }
    const displayName =
      typeof entry.display_name === "string" && entry.display_name
        ? entry.display_name
        : entry.slug;
    models.push({
      id: entry.slug,
      provider: providerId,
      display_name: displayName,
      context_window: entry.context_window || 272000,
      max_output_tokens: entry.max_output_tokens || 32768,
      supports_thinking: true,
      supports_tools: true,
      supports_vision: true,
      supports_cache: true,
      supports_structured_output: true,
    });
  }
  return models;
}

function parseErrorBody(bodyText) {
  let data = null;
  if (typeof bodyText === "string") {
    try {
      data = JSON.parse(bodyText);
    } catch {
      data = null;
    }
  } else if (bodyText && typeof bodyText === "object") {
    data = bodyText;
  }
  const parts = [];
  let code = "";
  let type = "";
  let message = "";
  if (data === null && typeof bodyText === "string") {
    parts.push(bodyText);
  }
  if (data && typeof data === "object") {
    if (typeof data.detail === "string") parts.push(data.detail);
    else if (data.detail && typeof data.detail === "object") {
      parts.push(safeJsonStringify(data.detail));
    }
    const err =
      typeof data.error === "string"
        ? { message: data.error }
        : data.error && typeof data.error === "object"
          ? data.error
          : null;
    if (err) {
      if (typeof err.code === "string") code = err.code;
      if (typeof err.type === "string") type = err.type;
      if (typeof err.message === "string") {
        message = err.message;
        parts.push(err.message);
      }
    }
    if (!code && typeof data.code === "string") code = data.code;
    if (!type && typeof data.type === "string") type = data.type;
    if (!message && typeof data.message === "string") {
      message = data.message;
      parts.push(data.message);
    }
  }
  return {
    code,
    type,
    message,
    haystack: `${code} ${type} ${parts.join(" ")}`.toLowerCase(),
  };
}

export function classifySiwcHttpError(status, bodyText) {
  const parsed = parseErrorBody(bodyText);
  const haystack = parsed.haystack;
  if (status === 401) {
    return { kind: "auth_expired", retryable: false, needsRefresh: true };
  }
  const isUsageLimit =
    haystack.includes("subscription_sharing_usage_limit_exceeded") ||
    haystack.includes("usage_limit_exceeded") ||
    (status === 429 &&
      (haystack.includes("usage_limit") || haystack.includes("usage limit")));
  if (isUsageLimit) {
    return { kind: "rate_limited", error_details: { usage_limit: true } };
  }
  if (
    haystack.includes("subscription_sharing_usage_unavailable") ||
    haystack.includes("usage_unavailable")
  ) {
    return { kind: "transient" };
  }
  if (
    haystack.includes("context_length_exceeded") ||
    haystack.includes("context_overflow")
  ) {
    return { kind: "context_overflow" };
  }
  if (
    status === 408 ||
    status === 429 ||
    (typeof status === "number" && status >= 500 && status <= 599)
  ) {
    return { kind: "transient" };
  }
  return { kind: "permanent" };
}

function classifyStreamFailure(errorObject) {
  const obj =
    errorObject && typeof errorObject === "object" ? errorObject : {};
  const code = String(
    obj.code ?? obj.type ?? obj.error_code ?? obj.errorCode ?? "",
  );
  const message = String(obj.message ?? obj.detail ?? "");
  const haystack = `${code} ${message}`.toLowerCase();
  if (
    haystack.includes("subscription_sharing_usage_limit_exceeded") ||
    haystack.includes("usage_limit_exceeded") ||
    haystack.includes("usage limit")
  ) {
    return {
      kind: "rate_limited",
      error_details: { usage_limit: true },
      message: sanitizeErrorText(message, "ChatGPT usage limit exceeded"),
    };
  }
  if (
    haystack.includes("subscription_sharing_usage_unavailable") ||
    haystack.includes("usage_unavailable")
  ) {
    return {
      kind: "transient",
      message: sanitizeErrorText(
        message,
        "ChatGPT subscription usage is temporarily unavailable",
      ),
    };
  }
  if (haystack.includes("context_length_exceeded")) {
    return {
      kind: "context_overflow",
      message: sanitizeErrorText(message, "Context length exceeded"),
    };
  }
  if (
    haystack.includes("invalid_grant") ||
    haystack.includes("auth_expired") ||
    haystack.includes("unauthorized")
  ) {
    return {
      kind: "auth_expired",
      retryable: false,
      needsRefresh: true,
      message: sanitizeErrorText(message, "ChatGPT authorization expired"),
    };
  }
  if (
    haystack.includes("invalid_request") ||
    haystack.includes("invalid_request_error")
  ) {
    return {
      kind: "permanent",
      message: sanitizeErrorText(message, "SIWC request was rejected"),
    };
  }
  return {
    kind: "transient",
    message: sanitizeErrorText(message, "SIWC response failed"),
  };
}

function defaultErrorMessage(kind) {
  if (kind === "auth_expired") return "ChatGPT authorization expired";
  if (kind === "rate_limited") return "ChatGPT rate limit reached";
  if (kind === "context_overflow") return "Context length exceeded";
  if (kind === "permanent") return "SIWC request failed";
  return "SIWC transient failure";
}

function makeErrorFrame(info, context = {}) {
  const message =
    typeof info?.message === "string" && info.message
      ? info.message
      : defaultErrorMessage(info?.kind);
  const model = typeof context.model === "string" ? context.model : "";
  const provider =
    typeof context.provider === "string" && context.provider
      ? context.provider
      : "openai-siwc";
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
    error_kind: info?.kind || "transient",
    error_message: message,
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

// ---------------------------------------------------------------------------
// SSE event translator
// ---------------------------------------------------------------------------

function emptyUsage() {
  return {
    input: 0,
    output: 0,
    cache_read: 0,
    cache_write: 0,
    reasoning: 0,
  };
}

function pickNonNegativeInt(...values) {
  for (const value of values) {
    if (typeof value === "number" && Number.isFinite(value)) {
      return Math.max(0, Math.trunc(value));
    }
  }
  return 0;
}

function mapUsage(raw) {
  if (!raw || typeof raw !== "object") return null;
  const input = pickNonNegativeInt(
    raw.input_tokens,
    raw.inputTokens,
    raw.prompt_tokens,
    raw.input,
  );
  const output = pickNonNegativeInt(
    raw.output_tokens,
    raw.outputTokens,
    raw.completion_tokens,
    raw.output,
  );
  const cached = pickNonNegativeInt(
    raw.input_tokens_details?.cached_tokens,
    raw.cache_read_tokens,
    raw.cache_read,
    raw.cacheRead,
  );
  const cacheWrite = pickNonNegativeInt(
    raw.cache_write_tokens,
    raw.cache_write,
    raw.cacheWrite,
  );
  const reasoning = pickNonNegativeInt(
    raw.output_tokens_details?.reasoning_tokens,
    raw.reasoning_tokens,
    raw.reasoning,
  );
  const usage = {
    input,
    output,
    cache_read: cached,
    cache_write: cacheWrite,
    reasoning,
  };
  const cost =
    typeof raw.cost_usd === "number" && Number.isFinite(raw.cost_usd) && raw.cost_usd >= 0
      ? raw.cost_usd
      : typeof raw.costUsd === "number" && Number.isFinite(raw.costUsd) && raw.costUsd >= 0
        ? raw.costUsd
        : null;
  if (cost !== null) usage.cost_usd = cost;
  return usage;
}

function parseFunctionArguments(raw) {
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    return cloneJson(raw);
  }
  if (typeof raw !== "string") {
    return { _raw: raw === undefined || raw === null ? "" : String(raw) };
  }
  const trimmed = raw.trim();
  if (!trimmed) return {};
  try {
    const parsed = JSON.parse(trimmed);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed;
    }
    return { _raw: raw };
  } catch {
    return { _raw: raw };
  }
}

export function createSseEventTranslator({
  model = "",
  provider = "openai-siwc",
  toolNameMap = new Map(),
  nowMs,
} = {}) {
  const providerName = typeof provider === "string" && provider ? provider : "openai-siwc";
  const modelName = typeof model === "string" ? model : "";
  const fixedTimestamp = (() => {
    if (typeof nowMs === "function") {
      const value = nowMs();
      if (typeof value === "number" && Number.isFinite(value)) return value;
      return Date.now();
    }
    if (typeof nowMs === "number" && Number.isFinite(nowMs)) return nowMs;
    return Date.now();
  })();

  const message = {
    role: "assistant",
    content: [],
    provider: providerName,
    model: modelName,
    usage: emptyUsage(),
    stop_reason: "end",
    timestamp: fixedTimestamp,
  };

  const entries = new Map();
  const itemIdAliases = new Map();
  const outputIndexAliases = new Map();
  let anonymousCounter = 0;
  let started = false;
  let terminal = false;
  let usageEmitted = false;
  let finished = false;
  let buffer = "";
  let currentEvent = "";
  let dataLines = [];

  function cloneBlock(block) {
    if (!block || typeof block !== "object") return block;
    return {
      ...block,
      ...(block.arguments !== undefined
        ? { arguments: cloneJson(block.arguments) }
        : {}),
    };
  }

  function snapshot() {
    return {
      role: "assistant",
      content: message.content.map(cloneBlock),
      provider: message.provider,
      model: message.model,
      usage: { ...message.usage },
      stop_reason: message.stop_reason,
      timestamp: message.timestamp,
    };
  }

  function ensureStart(out) {
    if (started) return;
    started = true;
    out.push({ type: "start", partial: snapshot() });
  }

  function registerBase(base, itemId, outputIndex) {
    if (itemId) itemIdAliases.set(`id:${itemId}`, base);
    if (outputIndex !== undefined && outputIndex !== null) {
      outputIndexAliases.set(String(outputIndex), base);
    }
  }

  function resolveOrCreateBase(itemId, outputIndex) {
    const idKey = itemId ? `id:${itemId}` : null;
    const outKey =
      outputIndex !== undefined && outputIndex !== null
        ? String(outputIndex)
        : null;
    if (idKey && itemIdAliases.has(idKey)) return itemIdAliases.get(idKey);
    if (outKey && outputIndexAliases.has(outKey)) {
      const base = outputIndexAliases.get(outKey);
      if (idKey) itemIdAliases.set(idKey, base);
      return base;
    }
    const base = idKey || (outKey ? `idx:${outKey}` : `anon:${anonymousCounter++}`);
    registerBase(base, itemId, outputIndex);
    return base;
  }

  function findBase(itemId, outputIndex) {
    const idKey = itemId ? `id:${itemId}` : null;
    const outKey =
      outputIndex !== undefined && outputIndex !== null
        ? String(outputIndex)
        : null;
    if (idKey && itemIdAliases.has(idKey)) return itemIdAliases.get(idKey);
    if (outKey && outputIndexAliases.has(outKey)) {
      return outputIndexAliases.get(outKey);
    }
    return null;
  }

  function textEntryKey(base, kind, contentIndex) {
    return `${base}::${kind}::${contentIndex}`;
  }

  function ensureTextEntry(kind, itemId, outputIndex, contentIndex, out) {
    const base = resolveOrCreateBase(itemId, outputIndex);
    const ci = Number.isInteger(contentIndex) ? contentIndex : 0;
    const key = textEntryKey(base, kind, ci);
    let entry = entries.get(key);
    if (!entry) {
      const block =
        kind === "text"
          ? { type: "text", text: "" }
          : { type: "thinking", text: "" };
      entry = {
        kind,
        baseKey: base,
        contentIndex: ci,
        started: false,
        ended: false,
        block,
      };
      message.content.push(block);
      entries.set(key, entry);
    }
    if (!entry.started) {
      entry.started = true;
      out.push({
        type: kind === "text" ? "text_start" : "thinking_start",
        partial: snapshot(),
      });
    }
    return entry;
  }

  function emitTextDelta(entry, delta, out) {
    if (!entry.started) {
      entry.started = true;
      out.push({
        type: entry.kind === "text" ? "text_start" : "thinking_start",
        partial: snapshot(),
      });
    }
    if (typeof delta !== "string" || delta.length === 0) return;
    const field = "text";
    entry.block[field] = `${entry.block[field] || ""}${delta}`;
    out.push({
      type: entry.kind === "text" ? "text_delta" : "thinking_delta",
      delta,
    });
  }

  function finalizeTextEntry(entry, finalText, out) {
    if (!entry.started) {
      entry.started = true;
      out.push({
        type: entry.kind === "text" ? "text_start" : "thinking_start",
        partial: snapshot(),
      });
    }
    const field = "text";
    const current =
      typeof entry.block[field] === "string" ? entry.block[field] : "";
    if (entry.ended) {
      if (typeof finalText === "string" && finalText && !current) {
        entry.block[field] = finalText;
      }
      return;
    }
    if (typeof finalText === "string" && finalText !== current) {
      if (finalText.startsWith(current) && finalText.length > current.length) {
        const suffix = finalText.slice(current.length);
        entry.block[field] = finalText;
        if (suffix) {
          out.push({
            type: entry.kind === "text" ? "text_delta" : "thinking_delta",
            delta: suffix,
          });
        }
      } else {
        entry.block[field] = finalText;
      }
    }
    entry.ended = true;
    out.push({
      type: entry.kind === "text" ? "text_end" : "thinking_end",
      partial: snapshot(),
    });
  }

  function functionEntryKey(base) {
    return `${base}::functioncall`;
  }

  function ensureFunctionEntry(
    { item, itemId, outputIndex, nameHint },
    out,
    emitStart = true,
  ) {
    const base = resolveOrCreateBase(itemId, outputIndex);
    const key = functionEntryKey(base);
    let entry = entries.get(key);
    if (!entry) {
      const itemObject = item && typeof item === "object" ? item : {};
      const explicitCallId =
        typeof itemObject.call_id === "string" && itemObject.call_id
          ? itemObject.call_id
          : "";
      const callId =
        explicitCallId ||
        (typeof itemObject.id === "string" && itemObject.id
          ? itemObject.id
          : "") ||
        (typeof itemId === "string" && itemId ? itemId : "") ||
        `call_${outputIndex !== undefined && outputIndex !== null ? outputIndex : anonymousCounter++}`;
      const wireName =
        typeof itemObject.name === "string" && itemObject.name
          ? itemObject.name
          : typeof nameHint === "string"
            ? nameHint
            : "";
      const name = decodeToolName(wireName, toolNameMap);
      const block = {
        type: "function_call",
        id: callId,
        function_id: name,
        arguments: {},
      };
      entry = {
        kind: "functioncall",
        baseKey: base,
        started: false,
        ended: false,
        hadDelta: false,
        argsBuffer: "",
        callId,
        callIdKnown: Boolean(explicitCallId),
        wireName,
        name,
        block,
      };
      message.content.push(block);
      entries.set(key, entry);
    } else if (item && typeof item === "object") {
      if (
        typeof item.call_id === "string" &&
        item.call_id &&
        !entry.callIdKnown
      ) {
        entry.callId = item.call_id;
        entry.callIdKnown = true;
        entry.block.id = item.call_id;
      }
      if (typeof item.name === "string" && item.name && !entry.wireName) {
        entry.wireName = item.name;
        entry.name = decodeToolName(item.name, toolNameMap);
        entry.block.function_id = entry.name;
      }
    }
    if (emitStart && !entry.started) {
      entry.started = true;
      out.push({
        type: "functioncall_start",
        partial: snapshot(),
      });
    }
    return entry;
  }

  function findFunctionEntry(itemId, outputIndex) {
    const base = findBase(itemId, outputIndex);
    if (!base) return null;
    return entries.get(functionEntryKey(base)) || null;
  }

  function emitFunctionDelta(entry, delta, out) {
    if (!entry.started) {
      entry.started = true;
      out.push({
        type: "functioncall_start",
        partial: snapshot(),
      });
    }
    if (typeof delta !== "string" || delta.length === 0) return;
    entry.argsBuffer += delta;
    entry.hadDelta = true;
    out.push({ type: "functioncall_delta", id: entry.callId, delta });
  }

  function finalizeFunctionEntry(entry, rawArguments, out) {
    if (!entry.started) {
      entry.started = true;
      out.push({
        type: "functioncall_start",
        partial: snapshot(),
      });
    }
    let argsString;
    if (typeof rawArguments === "string") {
      argsString = rawArguments;
    } else if (rawArguments === undefined || rawArguments === null) {
      argsString = entry.argsBuffer;
    } else {
      argsString = safeJsonStringify(rawArguments);
    }
    if (argsString && !entry.hadDelta) {
      entry.argsBuffer = argsString;
      entry.hadDelta = true;
      out.push({
        type: "functioncall_delta",
        id: entry.callId,
        delta: argsString,
      });
    } else if (argsString) {
      entry.argsBuffer = argsString;
    }
    const parsed = parseFunctionArguments(
      argsString || entry.argsBuffer || "{}",
    );
    entry.block.arguments = parsed;
    if (!entry.ended) {
      entry.ended = true;
      out.push({
        type: "functioncall_end",
        partial: snapshot(),
      });
    }
  }

  function emitUsage(out, rawUsage) {
    const mapped = mapUsage(rawUsage);
    if (!mapped || usageEmitted) return;
    usageEmitted = true;
    message.usage = mapped;
    out.push({ type: "usage", usage: { ...mapped } });
  }

  function closeOpenEntries(out) {
    for (const entry of entries.values()) {
      if (entry.kind === "text" || entry.kind === "thinking") {
        if (entry.started && !entry.ended) {
          finalizeTextEntry(entry, undefined, out);
        }
      } else if (entry.kind === "functioncall") {
        if (entry.started && !entry.ended) {
          finalizeFunctionEntry(entry, entry.argsBuffer, out);
        }
      }
    }
  }

  function reasoningItemText(item) {
    const pieces = [];
    if (Array.isArray(item.summary)) {
      for (const part of item.summary) {
        if (typeof part === "string" && part) pieces.push(part);
        else if (part && typeof part === "object" && typeof part.text === "string" && part.text) {
          pieces.push(part.text);
        }
      }
    }
    if (Array.isArray(item.content)) {
      for (const part of item.content) {
        if (typeof part === "string" && part) pieces.push(part);
        else if (part && typeof part === "object" && typeof part.text === "string" && part.text) {
          pieces.push(part.text);
        }
      }
    }
    return pieces.join("\n\n");
  }

  function finalizeItem(item, outputIndex, out) {
    if (!item || typeof item !== "object") return;
    const itemId = typeof item.id === "string" && item.id ? item.id : null;
    const itemType = String(item.type ?? "");
    if (itemType === "message") {
      const content = Array.isArray(item.content) ? item.content : [];
      for (let index = 0; index < content.length; index += 1) {
        const part = content[index];
        let text = null;
        if (typeof part === "string") {
          text = part;
        } else if (part && typeof part === "object") {
          const partType = String(part.type ?? "").toLowerCase();
          if (
            partType === "output_text" ||
            partType === "text" ||
            partType === "input_text"
          ) {
            text = typeof part.text === "string" ? part.text : "";
          }
        }
        if (text === null) continue;
        const entry = ensureTextEntry("text", itemId, outputIndex, index, out);
        finalizeTextEntry(entry, text, out);
      }
      return;
    }
    if (itemType === "reasoning") {
      const finalText = reasoningItemText(item);
      const base = resolveOrCreateBase(itemId, outputIndex);
      const key = textEntryKey(base, "thinking", 0);
      let entry = entries.get(key);
      if (!entry) {
        if (!finalText) return;
        entry = ensureTextEntry("thinking", itemId, outputIndex, 0, out);
      }
      finalizeTextEntry(entry, finalText || undefined, out);
      return;
    }
    if (itemType === "function_call") {
      const entry = ensureFunctionEntry(
        { item, itemId, outputIndex },
        out,
        true,
      );
      if (entry.ended) return;
      let rawArguments;
      if (typeof item.arguments === "string" && item.arguments) {
        rawArguments = item.arguments;
      } else if (item.arguments !== undefined && item.arguments !== null) {
        rawArguments = item.arguments;
      } else {
        rawArguments = entry.argsBuffer;
      }
      finalizeFunctionEntry(entry, rawArguments, out);
    }
  }

  function finalizeOutputItems(items, out) {
    if (!Array.isArray(items)) return;
    for (let index = 0; index < items.length; index += 1) {
      finalizeItem(items[index], index, out);
    }
  }

  function finishDone(resp, out, stopReasonOverride) {
    if (terminal) return;
    ensureStart(out);
    const response = resp && typeof resp === "object" ? resp : {};
    finalizeOutputItems(response.output, out);
    closeOpenEntries(out);
    if (response.usage) emitUsage(out, response.usage);
    let stopReason = stopReasonOverride;
    if (!stopReason) {
      stopReason = message.content.some(
        (block) => block && block.type === "function_call",
      )
        ? "function_call"
        : "end";
    }
    message.stop_reason = stopReason;
    terminal = true;
    out.push({ type: "done", message: snapshot() });
  }

  function emitErrorFrame(info, out, alreadyClosed = false) {
    if (terminal) return;
    if (!alreadyClosed) closeOpenEntries(out);
    message.stop_reason = "error";
    terminal = true;
    out.push(
      makeErrorFrame(info, {
        model: modelName,
        provider: providerName,
        timestamp: fixedTimestamp,
      }),
    );
  }

  function handleEvent(obj, eventName, out) {
    if (!obj || typeof obj !== "object" || terminal) return;
    const type =
      typeof obj.type === "string" && obj.type ? obj.type : eventName;
    if (!type) return;
    ensureStart(out);

    switch (type) {
      case "response.created":
      case "response.in_progress":
        return;
      case "response.output_item.added": {
        const item = obj.item && typeof obj.item === "object" ? obj.item : {};
        const itemId =
          typeof item.id === "string" && item.id
            ? item.id
            : typeof obj.item_id === "string"
              ? obj.item_id
              : null;
        const outputIndex = obj.output_index;
        resolveOrCreateBase(itemId, outputIndex);
        if (item.type === "function_call") {
          ensureFunctionEntry({ item, itemId, outputIndex }, out, true);
        }
        return;
      }
      case "response.content_part.added":
        return;
      case "response.output_text.delta": {
        const entry = ensureTextEntry(
          "text",
          obj.item_id || null,
          obj.output_index,
          obj.content_index,
          out,
        );
        emitTextDelta(
          entry,
          typeof obj.delta === "string" ? obj.delta : "",
          out,
        );
        return;
      }
      case "response.output_text.done": {
        const entry = ensureTextEntry(
          "text",
          obj.item_id || null,
          obj.output_index,
          obj.content_index,
          out,
        );
        finalizeTextEntry(
          entry,
          typeof obj.text === "string" ? obj.text : undefined,
          out,
        );
        return;
      }
      case "response.reasoning_summary_text.delta":
      case "response.reasoning_text.delta": {
        const entry = ensureTextEntry(
          "thinking",
          obj.item_id || null,
          obj.output_index,
          obj.content_index,
          out,
        );
        emitTextDelta(
          entry,
          typeof obj.delta === "string" ? obj.delta : "",
          out,
        );
        return;
      }
      case "response.reasoning_summary_text.done":
      case "response.reasoning_text.done": {
        const entry = ensureTextEntry(
          "thinking",
          obj.item_id || null,
          obj.output_index,
          obj.content_index,
          out,
        );
        finalizeTextEntry(
          entry,
          typeof obj.text === "string" ? obj.text : undefined,
          out,
        );
        return;
      }
      case "response.function_call_arguments.delta": {
        let entry = findFunctionEntry(obj.item_id || null, obj.output_index);
        if (!entry) {
          entry = ensureFunctionEntry(
            {
              itemId: obj.item_id || null,
              outputIndex: obj.output_index,
              nameHint: obj.name,
            },
            out,
            true,
          );
        }
        emitFunctionDelta(
          entry,
          typeof obj.delta === "string" ? obj.delta : "",
          out,
        );
        return;
      }
      case "response.function_call_arguments.done": {
        let entry = findFunctionEntry(obj.item_id || null, obj.output_index);
        if (!entry) {
          entry = ensureFunctionEntry(
            {
              itemId: obj.item_id || null,
              outputIndex: obj.output_index,
              nameHint: obj.name,
            },
            out,
            true,
          );
        }
        const rawArguments =
          obj.arguments !== undefined
            ? obj.arguments
            : obj.args !== undefined
              ? obj.args
              : entry.argsBuffer;
        finalizeFunctionEntry(entry, rawArguments, out);
        return;
      }
      case "response.output_item.done": {
        finalizeItem(obj.item, obj.output_index, out);
        return;
      }
      case "response.completed": {
        finishDone(obj.response, out, null);
        return;
      }
      case "response.incomplete": {
        const resp =
          obj.response && typeof obj.response === "object" ? obj.response : {};
        const reason = resp.incomplete_details?.reason;
        const stopReason = reason === "max_output_tokens" ? "length" : "end";
        finishDone(resp, out, stopReason);
        return;
      }
      case "response.cancelled": {
        finishDone(obj.response, out, "aborted");
        return;
      }
      case "response.failed": {
        const resp =
          obj.response && typeof obj.response === "object" ? obj.response : {};
        closeOpenEntries(out);
        if (resp.usage) emitUsage(out, resp.usage);
        const info = classifyStreamFailure(
          resp.error ||
            obj.error ||
            obj.error_data || {
              code: obj.code,
              type: obj.type,
              message: obj.message || obj.detail,
            },
        );
        emitErrorFrame(info, out, true);
        return;
      }
      case "error": {
        const info = classifyStreamFailure(obj.error || obj);
        emitErrorFrame(info, out, false);
        return;
      }
      default:
        return;
    }
  }

  function flushEvent(out) {
    if (dataLines.length === 0) {
      currentEvent = "";
      return;
    }
    const data = dataLines.join("\n");
    const eventName = currentEvent;
    dataLines = [];
    currentEvent = "";
    if (terminal) return;
    const trimmed = data.trim();
    if (!trimmed) return;
    if (trimmed === "[DONE]") {
      finishDone(null, out, null);
      return;
    }
    let obj;
    try {
      obj = JSON.parse(trimmed);
    } catch {
      return;
    }
    handleEvent(obj, eventName, out);
  }

  function processLine(line, out) {
    if (terminal) return;
    if (line === "") {
      flushEvent(out);
      return;
    }
    if (line.startsWith(":")) return;
    const colon = line.indexOf(":");
    const field = colon === -1 ? line : line.slice(0, colon);
    let value = colon === -1 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") currentEvent = value.trim();
    else if (field === "data") dataLines.push(value);
  }

  function pushChunk(utf8Text) {
    const out = [];
    if (finished) return out;
    buffer += typeof utf8Text === "string" ? utf8Text : String(utf8Text ?? "");
    let newlineIndex = buffer.indexOf("\n");
    while (newlineIndex !== -1) {
      let line = buffer.slice(0, newlineIndex);
      buffer = buffer.slice(newlineIndex + 1);
      if (line.endsWith("\r")) line = line.slice(0, -1);
      processLine(line, out);
      newlineIndex = buffer.indexOf("\n");
    }
    return out;
  }

  function finish() {
    const out = [];
    if (finished) return out;
    finished = true;
    if (buffer.length > 0) {
      let line = buffer;
      buffer = "";
      if (line.endsWith("\r")) line = line.slice(0, -1);
      processLine(line, out);
    }
    flushEvent(out);
    if (!terminal) {
      closeOpenEntries(out);
      emitErrorFrame(
        {
          kind: "transient",
          message: "SIWC stream ended before completion",
        },
        out,
        true,
      );
    }
    return out;
  }

  return { pushChunk, finish };
}

// ---------------------------------------------------------------------------
// Offline self-check (zero network, zero engine, zero secret reads)
// ---------------------------------------------------------------------------

function selfcheckAssert(condition, label) {
  if (!condition) throw new Error(`selfcheck failed: ${label}`);
}

function runSelfcheck() {
  selfcheckAssert(
    FORBIDDEN_RESPONSE_FIELDS instanceof Set &&
      FORBIDDEN_RESPONSE_FIELDS.size === 16,
    "forbidden field set size",
  );
  for (const field of [
    "background",
    "conversation",
    "max_output_tokens",
    "max_tool_calls",
    "metadata",
    "moderation",
    "multi_agent",
    "prompt",
    "prompt_cache_retention",
    "safety_identifier",
    "temperature",
    "top_logprobs",
    "top_p",
    "truncation",
    "user",
    "previous_response_id",
  ]) {
    selfcheckAssert(
      FORBIDDEN_RESPONSE_FIELDS.has(field),
      `forbidden field present: ${field}`,
    );
  }

  selfcheckAssert(
    encodeToolName("harness::tool::x") === "harness__tool__x",
    "encodeToolName",
  );
  const toolMap = buildToolNameMap([
    { name: "harness::tool::x", description: "d", parameters: { type: "object" } },
  ]);
  selfcheckAssert(
    decodeToolName("harness__tool__x", toolMap) === "harness::tool::x",
    "decodeToolName map",
  );
  selfcheckAssert(
    decodeToolName("harness__tool__x", null) === "harness::tool::x",
    "decodeToolName fallback",
  );

  const reordered = reorderDisplacedResults([
    {
      role: "assistant",
      content: [
        { type: "text", text: "calling" },
        { type: "function_call", id: "call_1", name: "harness::tool::x", arguments: "{}" },
      ],
    },
    { role: "user", content: "between" },
    { role: "function_result", call_id: "call_1", content: { ok: true } },
  ]);
  selfcheckAssert(reordered[0].role === "assistant", "reorder assistant first");
  selfcheckAssert(
    reordered[1].role === "function_result" && reordered[1].call_id === "call_1",
    "reorder result after assistant",
  );
  selfcheckAssert(reordered[2].role === "user", "reorder keeps remaining order");

  const body = buildSiwcResponsesBody({
    model: "gpt-5",
    system_prompt: "System rule",
    session_id: "sess-1",
    thinking_level: "high",
    response_format: { type: "json_object" },
    max_output_tokens: 999,
    temperature: 0.4,
    tools: [
      {
        name: "harness::tool::x",
        description: "Tool desc",
        parameters: { type: "object", properties: { q: { type: "string" } } },
      },
    ],
    messages: [
      { role: "system", content: "Extra system rule" },
      {
        role: "user",
        content: [
          { type: "text", text: "hello" },
          { type: "image", url: "data:image/png;base64,AAAA" },
        ],
      },
      {
        role: "assistant",
        content: [
          { type: "thinking", text: "hidden reasoning" },
          { type: "text", text: "calling tool" },
          {
            type: "function_call",
            id: "call_1",
            function_id: "harness::tool::x",
            arguments: { q: "hi" },
          },
        ],
      },
      { role: "user", content: "displaced" },
      { role: "function_result", call_id: "call_1", content: { ok: true } },
    ],
  });
  selfcheckAssert(body.store === false, "body store false");
  selfcheckAssert(body.stream === true, "body stream true");
  selfcheckAssert(body.instructions.includes("System rule"), "body instructions");
  selfcheckAssert(body.instructions.includes("Extra system rule"), "body extra system");
  selfcheckAssert(body.prompt_cache_key === "sess-1", "body cache key");
  selfcheckAssert(body.reasoning?.effort === "high", "body reasoning effort");
  selfcheckAssert(body.text?.format?.type === "json_object", "body response format");
  selfcheckAssert(body.tools?.[0]?.name === "harness__tool__x", "body encoded tool");
  selfcheckAssert(body.tools?.[0]?.strict === false, "body tool strict false");
  for (const key of Object.keys(body)) {
    selfcheckAssert(
      !FORBIDDEN_RESPONSE_FIELDS.has(key),
      `body excludes forbidden field ${key}`,
    );
  }
  selfcheckAssert(
    body.input.every((item) => item.role !== "system"),
    "body input has no role system",
  );
  const userItem = body.input.find((item) => item.role === "user");
  selfcheckAssert(
    userItem?.content?.some((part) => part.type === "input_text") &&
      userItem?.content?.some((part) => part.type === "input_image"),
    "body user text and image parts",
  );
  const assistantItem = body.input.find(
    (item) => item.type === "message" && item.role === "assistant",
  );
  selfcheckAssert(
    assistantItem?.content?.length === 1 &&
      assistantItem?.content?.[0]?.type === "output_text" &&
      assistantItem?.content?.[0]?.text === "calling tool",
    "body assistant output_text",
  );
  const callItem = body.input.find((item) => item.type === "function_call");
  selfcheckAssert(
    callItem?.call_id === "call_1" &&
      callItem?.name === "harness__tool__x" &&
      callItem?.arguments === '{"q":"hi"}',
    "body assistant function_call item",
  );
  const resultItem = body.input.find(
    (item) => item.type === "function_call_output",
  );
  selfcheckAssert(
    resultItem?.call_id === "call_1" && resultItem?.output === '{"ok":true}',
    "body function_call_output item",
  );
  const callIndex = body.input.indexOf(callItem);
  const resultIndex = body.input.indexOf(resultItem);
  selfcheckAssert(
    resultIndex === callIndex + 1,
    "body reorders function_result after function_call",
  );

  let rejected = false;
  try {
    assertSiwcBodyCompliant({ ...body, temperature: 0.5 });
  } catch {
    rejected = true;
  }
  selfcheckAssert(rejected, "assert rejects forbidden field");
  rejected = false;
  try {
    assertSiwcBodyCompliant({ ...body, store: true });
  } catch {
    rejected = true;
  }
  selfcheckAssert(rejected, "assert rejects store true");
  rejected = false;
  try {
    assertSiwcBodyCompliant({ ...body, stream: false });
  } catch {
    rejected = true;
  }
  selfcheckAssert(rejected, "assert rejects stream false");
  rejected = false;
  try {
    assertSiwcBodyCompliant({
      ...body,
      input: [{ type: "message", role: "system", content: [] }],
    });
  } catch {
    rejected = true;
  }
  selfcheckAssert(rejected, "assert rejects role system input");
  rejected = false;
  try {
    assertSiwcBodyCompliant({ ...body, extra_field: true });
  } catch {
    rejected = true;
  }
  selfcheckAssert(rejected, "assert rejects allowlist violation");

  const sectionsBody = buildSiwcResponsesBody({
    model: "gpt-5",
    system_sections: ["Section one", { text: "Section two" }],
    messages: [{ role: "user", content: "hi" }],
  });
  selfcheckAssert(
    sectionsBody.instructions === "Section one\n\nSection two",
    "system_sections join",
  );

  const catalog = parseSiwcModelsCatalog({
    models: [
      { visibility: "list", slug: "gpt-5.4", display_name: "GPT 5.4" },
      { visibility: "hidden", slug: "gpt-hidden" },
      { visibility: "list", slug: "" },
      { slug: "gpt-5.2", display_name: "GPT 5.2" },
    ],
  });
  selfcheckAssert(catalog.length === 2, "catalog count");
  selfcheckAssert(
    catalog[0].id === "gpt-5.4" &&
      catalog[0].provider === "openai-siwc" &&
      catalog[0].display_name === "GPT 5.4" &&
      catalog[0].context_window === 272000 &&
      catalog[0].supports_structured_output === true,
    "catalog first model",
  );
  selfcheckAssert(catalog[1].id === "gpt-5.2", "catalog second model");
  selfcheckAssert(
    parseSiwcModelsCatalog({ data: [{ id: "api-key-shape" }] }).length === 0,
    "catalog ignores api key shape",
  );

  const authError = classifySiwcHttpError(401, '{"detail":"unauthorized"}');
  selfcheckAssert(
    authError.kind === "auth_expired" &&
      authError.retryable === false &&
      authError.needsRefresh === true,
    "classify 401 auth_expired",
  );
  const detailLimit = classifySiwcHttpError(
    400,
    '{"detail":"subscription_sharing_usage_limit_exceeded"}',
  );
  selfcheckAssert(
    detailLimit.kind === "rate_limited" &&
      detailLimit.error_details?.usage_limit === true,
    "classify detail usage limit",
  );
  const admissionLimit = classifySiwcHttpError(
    429,
    '{"error":{"code":"subscription_sharing_usage_limit_exceeded","message":"limit"}}',
  );
  selfcheckAssert(
    admissionLimit.kind === "rate_limited" &&
      admissionLimit.error_details?.usage_limit === true,
    "classify 429 usage limit",
  );
  const unavailable = classifySiwcHttpError(
    403,
    '{"detail":"subscription_sharing_usage_unavailable"}',
  );
  selfcheckAssert(unavailable.kind === "transient", "classify unavailable");
  const serverError = classifySiwcHttpError(503, "upstream unavailable");
  selfcheckAssert(serverError.kind === "transient", "classify 503");
  const contextError = classifySiwcHttpError(
    400,
    '{"error":{"code":"context_length_exceeded"}}',
  );
  selfcheckAssert(contextError.kind === "context_overflow", "classify context overflow");
  const permanent = classifySiwcHttpError(404, '{"detail":"not found"}');
  selfcheckAssert(permanent.kind === "permanent", "classify 404 permanent");
  const generic429 = classifySiwcHttpError(429, '{"detail":"too many requests"}');
  selfcheckAssert(generic429.kind === "transient", "classify generic 429");

  const sseEvents = [
    'event: response.created\ndata: {"type":"response.created","response":{"id":"resp_1","status":"in_progress"}}\n\n',
    'event: response.output_item.added\ndata: {"type":"response.output_item.added","output_index":0,"item":{"id":"msg_1","type":"message","role":"assistant","content":[]}}\n\n',
    'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","item_id":"msg_1","output_index":0,"content_index":0,"delta":"Hello "}\n\n',
    'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","item_id":"msg_1","output_index":0,"content_index":0,"delta":"world"}\n\n',
    'event: response.output_item.added\ndata: {"type":"response.output_item.added","output_index":1,"item":{"id":"fc_1","type":"function_call","call_id":"call_1","name":"harness__tool__x","arguments":""}}\n\n',
    'event: response.function_call_arguments.delta\ndata: {"type":"response.function_call_arguments.delta","item_id":"fc_1","output_index":1,"delta":"{\\"q\\":"}\n\n',
    'event: response.function_call_arguments.delta\ndata: {"type":"response.function_call_arguments.delta","item_id":"fc_1","output_index":1,"delta":"1}"}\n\n',
    'event: response.function_call_arguments.done\ndata: {"type":"response.function_call_arguments.done","item_id":"fc_1","output_index":1,"arguments":"{\\"q\\":1}"}\n\n',
    'event: response.output_text.done\ndata: {"type":"response.output_text.done","item_id":"msg_1","output_index":0,"content_index":0,"text":"Hello world"}\n\n',
    'event: response.completed\ndata: {"type":"response.completed","response":{"id":"resp_1","status":"completed","output":[{"id":"msg_1","type":"message","role":"assistant","content":[{"type":"output_text","text":"Hello world"}]},{"id":"fc_1","type":"function_call","call_id":"call_1","name":"harness__tool__x","arguments":"{\\"q\\":1}"}],"usage":{"input_tokens":10,"output_tokens":5,"total_tokens":15}}}\n\n',
  ].join("");
  const translator = createSseEventTranslator({
    model: "gpt-5",
    provider: "openai-siwc",
    toolNameMap: toolMap,
    nowMs: 1700000000000,
  });
  const frames = [];
  for (let i = 0; i < sseEvents.length; i += 11) {
    for (const frame of translator.pushChunk(sseEvents.slice(i, i + 11))) {
      frames.push(frame);
    }
  }
  for (const frame of translator.finish()) frames.push(frame);
  const types = frames.map((frame) => frame.type);
  selfcheckAssert(types[0] === "start", "sse starts with start");
  selfcheckAssert(
    frames[0].partial?.stop_reason === "end",
    "sse start partial stop_reason end",
  );
  selfcheckAssert(types.includes("text_start"), "sse text_start");
  selfcheckAssert(types.includes("text_delta"), "sse text_delta");
  selfcheckAssert(types.includes("text_end"), "sse text_end");
  selfcheckAssert(types.includes("functioncall_start"), "sse functioncall_start");
  selfcheckAssert(types.includes("functioncall_delta"), "sse functioncall_delta");
  selfcheckAssert(types.includes("functioncall_end"), "sse functioncall_end");
  selfcheckAssert(types.includes("usage"), "sse usage");
  selfcheckAssert(types.filter((type) => type === "done").length === 1, "sse single done");
  selfcheckAssert(types.filter((type) => type === "text_end").length === 1, "sse single text_end");
  const textDeltaText = frames
    .filter((frame) => frame.type === "text_delta")
    .map((frame) => frame.delta)
    .join("");
  selfcheckAssert(textDeltaText === "Hello world", "sse text delta text");
  const functionStart = frames.find(
    (frame) => frame.type === "functioncall_start",
  );
  const functionStartBlock = functionStart?.partial?.content?.find(
    (block) => block.type === "function_call",
  );
  selfcheckAssert(
    functionStartBlock?.function_id === "harness::tool::x" &&
      !("name" in (functionStartBlock || {})),
    "sse functioncall_start block uses function_id",
  );
  const functionEnd = frames.find((frame) => frame.type === "functioncall_end");
  const functionEndBlock = functionEnd?.partial?.content?.find(
    (block) => block.type === "function_call",
  );
  selfcheckAssert(
    functionEndBlock?.id === "call_1" &&
      functionEndBlock?.function_id === "harness::tool::x" &&
      functionEndBlock?.arguments?.q === 1 &&
      !("name" in (functionEndBlock || {})),
    "sse functioncall_end parsed args",
  );
  selfcheckAssert(
    functionEnd?.id === undefined &&
      functionEnd?.name === undefined &&
      functionEnd?.arguments === undefined,
    "sse functioncall_end schema fields",
  );
  const functionDelta = frames.find((frame) => frame.type === "functioncall_delta");
  selfcheckAssert(
    functionDelta?.id === "call_1" && typeof functionDelta?.delta === "string",
    "sse functioncall_delta id",
  );
  const usageFrame = frames.find((frame) => frame.type === "usage");
  selfcheckAssert(
    usageFrame?.usage?.input === 10 &&
      usageFrame?.usage?.output === 5 &&
      usageFrame?.usage?.cache_read === 0 &&
      usageFrame?.usage?.cache_write === 0 &&
      usageFrame?.usage?.reasoning === 0 &&
      !("cost_usd" in (usageFrame?.usage || {})) &&
      !("total_tokens" in (usageFrame?.usage || {})),
    "sse usage frame",
  );
  const doneFrame = frames.find((frame) => frame.type === "done");
  selfcheckAssert(
    doneFrame?.message?.usage?.input === 10 &&
      doneFrame?.message?.usage?.output === 5 &&
      doneFrame?.message?.usage?.cache_read === 0 &&
      doneFrame?.message?.usage?.cache_write === 0 &&
      doneFrame?.message?.usage?.reasoning === 0 &&
      !("cost_usd" in (doneFrame?.message?.usage || {})) &&
      !("total_tokens" in (doneFrame?.message?.usage || {})),
    "sse done usage",
  );
  selfcheckAssert(
    doneFrame?.message?.stop_reason === "function_call",
    "sse done stop_reason function_call",
  );
  selfcheckAssert(
    doneFrame?.message?.content?.some((block) => block.type === "text" && block.text === "Hello world"),
    "sse done message text",
  );
  selfcheckAssert(
    doneFrame?.message?.content?.some(
      (block) =>
        block.type === "function_call" &&
        block.function_id === "harness::tool::x" &&
        block.arguments?.q === 1 &&
        !("name" in (block || {})),
    ),
    "sse done message function_call",
  );
  selfcheckAssert(
    frames.find((frame) => frame.type === "text_start")?.partial?.role === "assistant",
    "sse text_start partial",
  );

  const malformedTranslator = createSseEventTranslator({
    model: "gpt-5",
    provider: "openai-siwc",
    toolNameMap: new Map(),
    nowMs: 1700000000000,
  });
  const malformedFrames = [];
  const malformedSse = [
    'event: response.output_item.added\ndata: {"type":"response.output_item.added","output_index":0,"item":{"id":"fc_bad","type":"function_call","call_id":"call_bad","name":"tool","arguments":""}}\n\n',
    'event: response.function_call_arguments.done\ndata: {"type":"response.function_call_arguments.done","item_id":"fc_bad","output_index":0,"arguments":"not-json"}\n\n',
    'event: response.reasoning_summary_text.delta\ndata: {"type":"response.reasoning_summary_text.delta","item_id":"rs_bad","output_index":1,"content_index":0,"delta":"think "}\n\n',
    'event: response.reasoning_summary_text.delta\ndata: {"type":"response.reasoning_summary_text.delta","item_id":"rs_bad","output_index":1,"content_index":0,"delta":"more"}\n\n',
    'event: response.reasoning_summary_text.done\ndata: {"type":"response.reasoning_summary_text.done","item_id":"rs_bad","output_index":1,"content_index":0,"text":"think more"}\n\n',
    'event: response.incomplete\ndata: {"type":"response.incomplete","response":{"status":"incomplete","incomplete_details":{"reason":"max_output_tokens"},"output":[]}}\n\n',
  ].join("");
  for (let i = 0; i < malformedSse.length; i += 13) {
    for (const frame of malformedTranslator.pushChunk(malformedSse.slice(i, i + 13))) {
      malformedFrames.push(frame);
    }
  }
  for (const frame of malformedTranslator.finish()) malformedFrames.push(frame);
  const malformedEnd = malformedFrames.find(
    (frame) => frame.type === "functioncall_end",
  );
  const malformedEndBlock = malformedEnd?.partial?.content?.find(
    (block) => block.type === "function_call",
  );
  selfcheckAssert(
    malformedEndBlock?.function_id === "tool" &&
      malformedEndBlock?.arguments?._raw === "not-json",
    "malformed arguments fallback",
  );
  const incompleteDone = malformedFrames.find((frame) => frame.type === "done");
  selfcheckAssert(
    incompleteDone?.message?.stop_reason === "length",
    "incomplete max_output_tokens maps to length",
  );
  const thinkingBlock = incompleteDone?.message?.content?.find(
    (block) => block.type === "thinking",
  );
  selfcheckAssert(
    thinkingBlock?.text === "think more" &&
      !("thinking" in (thinkingBlock || {})),
    "thinking block uses text field",
  );
  selfcheckAssert(
    malformedFrames
      .filter((frame) => frame.partial)
      .every((frame) => frame.partial.stop_reason === "end"),
    "pre-final snapshots use end stop_reason",
  );

  const failedTranslator = createSseEventTranslator({
    model: "gpt-5",
    provider: "openai-siwc",
    toolNameMap: new Map(),
    nowMs: 1700000000000,
  });
  const failedFrames = [];
  const failedSse = [
    'event: response.created\ndata: {"type":"response.created","response":{"id":"resp_2","status":"in_progress"}}\n\n',
    'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","item_id":"msg_2","output_index":0,"content_index":0,"delta":"partial"}\n\n',
    'event: response.failed\ndata: {"type":"response.failed","response":{"id":"resp_2","status":"failed","error":{"code":"subscription_sharing_usage_limit_exceeded","message":"usage limit reached"}}}\n\n',
  ].join("");
  for (let i = 0; i < failedSse.length; i += 9) {
    for (const frame of failedTranslator.pushChunk(failedSse.slice(i, i + 9))) {
      failedFrames.push(frame);
    }
  }
  for (const frame of failedTranslator.finish()) failedFrames.push(frame);
  const errorFrame = failedFrames.find((frame) => frame.type === "error");
  selfcheckAssert(errorFrame, "failed stream emits error");
  selfcheckAssert(
    errorFrame?.error?.role === "assistant" &&
      Array.isArray(errorFrame?.error?.content) &&
      errorFrame.error.content.length === 0 &&
      errorFrame?.error?.stop_reason === "error" &&
      errorFrame?.error?.model === "gpt-5" &&
      errorFrame?.error?.provider === "openai-siwc" &&
      errorFrame?.error?.timestamp === 1700000000000 &&
      errorFrame?.error?.error_kind === "rate_limited" &&
      errorFrame?.error?.error_details?.usage_limit === true,
    "failed stream full AssistantMessage error frame",
  );
  selfcheckAssert(
    !failedFrames.some((frame) => frame.type === "done"),
    "failed stream has no done frame",
  );

  return true;
}

const isMain =
  typeof process !== "undefined" &&
  process.argv &&
  process.argv[1] &&
  pathToFileURL(process.argv[1]).href === import.meta.url;

if (isMain) {
  if (process.argv.includes("--selfcheck")) {
    try {
      runSelfcheck();
      console.log("siwc-responses selfcheck ok");
    } catch (error) {
      console.error(
        `siwc-responses selfcheck failed: ${sanitizeErrorText(error?.message, "unknown error")}`,
      );
      process.exitCode = 1;
    }
  } else {
    console.error("Usage: node siwc-responses.mjs --selfcheck");
    process.exitCode = 1;
  }
}
