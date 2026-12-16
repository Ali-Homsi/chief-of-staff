// Official OpenAI Sign in with ChatGPT (SIWC) token-sharing auth core.
// Node.js v22 built-ins only. No secrets are ever logged or placed in errors.

import crypto from "node:crypto";
import {
  chmod,
  link,
  lstat,
  mkdir,
  open,
  readFile,
  rename,
  unlink,
} from "node:fs/promises";
import { constants as fsConstants } from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";

export const SIWC_ISSUER = "https://auth.openai.com";
export const SIWC_RESOURCE = "https://api.openai.com/v1";
export const SIWC_SCOPES = Object.freeze([
  "openid",
  "profile",
  "email",
  "offline_access",
  "resource.invoke",
  "chatgpt.tokens.use.direct",
]);
export const SIWC_DIRECT_SCOPE = "chatgpt.tokens.use.direct";
export const DYNAMIC_CLIENT_ID = "dynamic_agent_client";

export const SIWC_DISCOVERY_URL = "https://auth.openai.com/.well-known/openid-configuration";
export const SIWC_AUTHORIZE_ENDPOINT = "https://auth.openai.com/api/accounts/authorize";
export const SIWC_TOKEN_ENDPOINT = "https://auth.openai.com/api/accounts/oauth/token";
export const SIWC_JWKS_URL = "https://auth.openai.com/.well-known/jwks.json";

const HOST_ID_RE =
  /^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const LOCK_STALE_MS = 30_000;
const LOCK_WAIT_MS = 35_000;
const OAUTH_TIMEOUT_MS = 30_000;

export class SiwcAuthError extends Error {
  constructor(message) {
    super(message);
    this.name = "SiwcAuthError";
  }
}

export class SiwcReauthRequiredError extends SiwcAuthError {
  constructor(message = "ChatGPT authorization requires sign-in again") {
    super(message);
    this.name = "SiwcReauthRequiredError";
  }
}

export class SiwcCredentialsMissingError extends SiwcAuthError {
  constructor(message = "credentials file not found") {
    super(message);
    this.name = "SiwcCredentialsMissingError";
  }
}

export function resolveConfigPaths(env = process.env) {
  const home = env.HOME || os.homedir();
  const configDir = path.resolve(
    env.III_CHATGPT_CONFIG_DIR || path.join(home, ".config", "iii-chatgpt"),
  );
  return {
    configDir,
    hostIdPath: path.join(configDir, "host-id"),
    credentialsPath: path.join(configDir, "credentials.json"),
    lockPath: path.join(configDir, ".refresh.lock"),
  };
}

function hasDirectScopeList(scopes) {
  const list = Array.isArray(scopes)
    ? scopes.filter((s) => typeof s === "string")
    : typeof scopes === "string"
      ? scopes.split(/\s+/).filter(Boolean)
      : [];
  return list.includes(SIWC_DIRECT_SCOPE);
}

export function hasDirectScope(scopes) {
  return hasDirectScopeList(scopes);
}

export function validateGrantedScopes(scopeString) {
  const parts = Array.isArray(scopeString)
    ? scopeString.filter((s) => typeof s === "string" && s)
    : typeof scopeString === "string"
      ? scopeString.split(/\s+/).filter(Boolean)
      : [];
  if (!parts.includes(SIWC_DIRECT_SCOPE)) {
    throw new SiwcAuthError(
      `required scope ${SIWC_DIRECT_SCOPE} was not granted`,
    );
  }
  return parts;
}

export function createPkcePair() {
  const verifier = crypto.randomBytes(32).toString("base64url");
  const challenge = crypto
    .createHash("sha256")
    .update(verifier)
    .digest("base64url");
  return { verifier, challenge, method: "S256" };
}

function isOpenAiHttpsUrl(raw) {
  let url;
  try {
    url = new URL(raw);
  } catch {
    return null;
  }
  if (url.protocol !== "https:") return null;
  if (url.username || url.password) return null;
  const host = url.hostname.toLowerCase();
  if (host !== "auth.openai.com" && !host.endsWith(".openai.com")) return null;
  return url;
}

function validateOpenAiEndpoint(raw, label) {
  if (typeof raw !== "string" || !raw) {
    throw new SiwcAuthError(`OIDC discovery is missing ${label}`);
  }
  if (!isOpenAiHttpsUrl(raw)) {
    throw new SiwcAuthError(`OIDC discovery returned an unsafe ${label}`);
  }
  return raw;
}

function validateLoopbackRedirect(raw) {
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new SiwcAuthError("redirect_uri is not a valid URL");
  }
  if (url.protocol !== "http:") {
    throw new SiwcAuthError("redirect_uri must use http on 127.0.0.1");
  }
  if (url.hostname !== "127.0.0.1") {
    throw new SiwcAuthError(
      "redirect_uri must use the exact loopback host 127.0.0.1",
    );
  }
  if (url.username || url.password) {
    throw new SiwcAuthError("redirect_uri must not contain credentials");
  }
  if (url.pathname !== "/auth/callback") {
    throw new SiwcAuthError("redirect_uri path must be /auth/callback");
  }
  if (url.search || url.hash) {
    throw new SiwcAuthError("redirect_uri must not contain a query or fragment");
  }
  return url;
}

export function buildAuthorizeUrl({
  authorizeEndpoint = SIWC_AUTHORIZE_ENDPOINT,
  clientId,
  hostId,
  agentNameHint,
  redirectUri,
  state,
  nonce,
  codeChallenge,
} = {}) {
  validateOpenAiEndpoint(authorizeEndpoint, "authorization_endpoint");
  validateLoopbackRedirect(redirectUri);
  if (typeof clientId !== "string" || !clientId) {
    throw new SiwcAuthError("clientId is required");
  }
  if (typeof hostId !== "string" || !HOST_ID_RE.test(hostId)) {
    throw new SiwcAuthError("hostId must be a urn:uuid:<v4> value");
  }
  if (typeof agentNameHint !== "string" || !agentNameHint) {
    throw new SiwcAuthError("agentNameHint is required");
  }
  if (typeof state !== "string" || !state) {
    throw new SiwcAuthError("state is required");
  }
  if (typeof nonce !== "string" || !nonce) {
    throw new SiwcAuthError("nonce is required");
  }
  if (typeof codeChallenge !== "string" || !codeChallenge) {
    throw new SiwcAuthError("codeChallenge is required");
  }

  const url = new URL(authorizeEndpoint);
  url.searchParams.set("client_id", clientId);
  url.searchParams.set("redirect_uri", redirectUri);
  url.searchParams.set("response_type", "code");
  url.searchParams.set("scope", SIWC_SCOPES.join(" "));
  url.searchParams.set("state", state);
  url.searchParams.set("nonce", nonce);
  url.searchParams.set("code_challenge", codeChallenge);
  url.searchParams.set("code_challenge_method", "S256");
  url.searchParams.set("resource", SIWC_RESOURCE);
  url.searchParams.set("ext_agent_host_id", hostId);
  url.searchParams.set("agent_name_hint", agentNameHint);
  return url.toString();
}

function decodeJwtPart(part, label) {
  if (typeof part !== "string" || !/^[A-Za-z0-9_-]+$/.test(part)) {
    throw new SiwcAuthError(`ID token ${label} is malformed`);
  }
  let parsed;
  try {
    parsed = JSON.parse(Buffer.from(part, "base64url").toString("utf8"));
  } catch {
    throw new SiwcAuthError(`ID token ${label} is malformed`);
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new SiwcAuthError(`ID token ${label} is malformed`);
  }
  return parsed;
}

function jwkForVerification(jwk, alg) {
  if (!jwk || typeof jwk !== "object") return null;
  if (jwk.use !== undefined && jwk.use !== "sig") return null;
  if (alg === "RS256") {
    if (jwk.kty !== "RSA") return null;
    return { kty: "RSA", n: jwk.n, e: jwk.e };
  }
  if (alg === "ES256") {
    if (jwk.kty !== "EC" || jwk.crv !== "P-256") return null;
    return { kty: "EC", crv: "P-256", x: jwk.x, y: jwk.y };
  }
  return null;
}

export function verifyIdToken({
  idToken,
  jwks,
  expectedIssuer = SIWC_ISSUER,
  expectedAudience,
  expectedNonce,
  nowSec = Math.floor(Date.now() / 1000),
} = {}) {
  if (typeof idToken !== "string" || !idToken) {
    throw new SiwcAuthError("ID token is required");
  }
  if (!Array.isArray(jwks) || jwks.length === 0) {
    throw new SiwcAuthError("JWKS keys are required");
  }
  if (typeof expectedIssuer !== "string" || !expectedIssuer) {
    throw new SiwcAuthError("expected issuer is required");
  }
  if (
    !(
      (typeof expectedAudience === "string" && expectedAudience.length > 0) ||
      (Array.isArray(expectedAudience) && expectedAudience.length > 0)
    )
  ) {
    throw new SiwcAuthError("expected audience is required");
  }
  if (typeof expectedNonce !== "string" || !expectedNonce) {
    throw new SiwcAuthError("expected nonce is required");
  }

  const segments = idToken.split(".");
  if (segments.length !== 3 || !segments[2]) {
    throw new SiwcAuthError("ID token is malformed");
  }
  const [headerPart, payloadPart, signaturePart] = segments;
  const header = decodeJwtPart(headerPart, "header");
  const payload = decodeJwtPart(payloadPart, "payload");

  const alg = header.alg;
  if (alg !== "RS256" && alg !== "ES256") {
    throw new SiwcAuthError("ID token uses an unsupported signature algorithm");
  }
  if (!/^[A-Za-z0-9_-]+$/.test(signaturePart)) {
    throw new SiwcAuthError("ID token signature is malformed");
  }
  const signature = Buffer.from(signaturePart, "base64url");
  const signingInput = Buffer.from(`${headerPart}.${payloadPart}`);

  const candidates = jwks.filter((jwk) => {
    if (!jwk || typeof jwk !== "object") return false;
    if (typeof header.kid === "string" && header.kid) {
      if (jwk.kid !== header.kid) return false;
    }
    return jwkForVerification(jwk, alg) !== null;
  });
  if (candidates.length === 0) {
    throw new SiwcAuthError("ID token signing key was not found");
  }

  let signatureValid = false;
  for (const jwk of candidates) {
    const keyMaterial = jwkForVerification(jwk, alg);
    if (!keyMaterial) continue;
    try {
      const publicKey = crypto.createPublicKey({
        key: keyMaterial,
        format: "jwk",
      });
      if (alg === "ES256") {
        signatureValid = crypto.verify(
          "sha256",
          signingInput,
          { key: publicKey, dsaEncoding: "ieee-p1363" },
          signature,
        );
      } else {
        signatureValid = crypto.verify(
          "sha256",
          signingInput,
          publicKey,
          signature,
        );
      }
      if (signatureValid) break;
    } catch {
      signatureValid = false;
    }
  }
  if (!signatureValid) {
    throw new SiwcAuthError("ID token signature verification failed");
  }

  if (payload.iss !== expectedIssuer) {
    throw new SiwcAuthError("ID token issuer mismatch");
  }
  const audiences = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
  const expectedAudiences = Array.isArray(expectedAudience)
    ? expectedAudience
    : [expectedAudience];
  if (!audiences.some((aud) => expectedAudiences.includes(aud))) {
    throw new SiwcAuthError("ID token audience mismatch");
  }
  if (typeof payload.exp !== "number" || !Number.isFinite(payload.exp)) {
    throw new SiwcAuthError("ID token expiry is missing");
  }
  if (!(payload.exp > nowSec)) {
    throw new SiwcAuthError("ID token has expired");
  }
  if (payload.nonce !== expectedNonce) {
    throw new SiwcAuthError("ID token nonce mismatch");
  }
  if (typeof payload.sub !== "string" || !payload.sub) {
    throw new SiwcAuthError("ID token subject is missing");
  }

  return {
    sub: payload.sub,
    email: typeof payload.email === "string" ? payload.email : "",
    exp: payload.exp,
  };
}

export async function ensurePrivateDir(dir) {
  try {
    const st = await lstat(dir);
    if (st.isSymbolicLink() || !st.isDirectory()) {
      throw new SiwcAuthError("config path is not a directory");
    }
    if ((st.mode & 0o777) !== 0o700) {
      await chmod(dir, 0o700);
    }
  } catch (err) {
    if (err && err.code === "ENOENT") {
      try {
        await mkdir(dir, { recursive: true, mode: 0o700 });
        await chmod(dir, 0o700);
      } catch (mkdirErr) {
        throw new SiwcAuthError(
          `failed to create config directory (${mkdirErr.code || "error"})`,
        );
      }
    } else if (err instanceof SiwcAuthError) {
      throw err;
    } else {
      throw new SiwcAuthError(
        `failed to inspect config directory (${err?.code || "error"})`,
      );
    }
  }
}

async function readHostIdFile(hostIdPath) {
  let st;
  try {
    st = await lstat(hostIdPath);
  } catch (err) {
    if (err.code === "ENOENT") return null;
    throw new SiwcAuthError(`failed to inspect host-id (${err.code || "error"})`);
  }
  if (st.isSymbolicLink() || !st.isFile()) {
    throw new SiwcAuthError("host-id path is not a regular file");
  }
  let raw;
  try {
    raw = await readFile(hostIdPath, "utf8");
  } catch (err) {
    throw new SiwcAuthError(`failed to read host-id (${err.code || "error"})`);
  }
  const value = raw.trim();
  if (!HOST_ID_RE.test(value)) {
    throw new SiwcAuthError("host-id file is invalid; refusing to overwrite");
  }
  if ((st.mode & 0o777) !== 0o600) {
    try {
      await chmod(hostIdPath, 0o600);
    } catch (err) {
      throw new SiwcAuthError(
        `failed to secure host-id permissions (${err?.code || "error"})`,
      );
    }
  }
  return value;
}

export async function ensureHostId(hostIdPath) {
  if (typeof hostIdPath !== "string" || !hostIdPath) {
    throw new SiwcAuthError("hostIdPath is required");
  }
  const dir = path.dirname(path.resolve(hostIdPath));
  await ensurePrivateDir(dir);

  const existing = await readHostIdFile(hostIdPath);
  if (existing) return existing;

  const hostId = `urn:uuid:${crypto.randomUUID()}`;
  const tmpPath = path.join(
    dir,
    `.host-id.tmp.${process.pid}.${crypto.randomBytes(8).toString("hex")}`,
  );
  let handle;
  try {
    handle = await open(tmpPath, "wx", 0o600);
    await handle.writeFile(`${hostId}\n`, "utf8");
    await handle.sync();
    await handle.chmod(0o600);
    await handle.close();
    handle = null;
    await link(tmpPath, hostIdPath);
    await unlink(tmpPath).catch(() => {});
    await fsyncDirBestEffort(dir);
    return hostId;
  } catch (err) {
    if (handle) await handle.close().catch(() => {});
    await unlink(tmpPath).catch(() => {});
    if (err && err.code === "EEXIST") {
      const raced = await readHostIdFile(hostIdPath);
      if (raced) return raced;
    }
    throw new SiwcAuthError(
      `failed to create host-id (${err?.code || "error"})`,
    );
  }
}

function assertCredentialRecord(record) {
  if (!record || typeof record !== "object" || Array.isArray(record)) {
    throw new SiwcAuthError("credentials schema is invalid");
  }
  if (record.version !== 1) {
    throw new SiwcAuthError("credentials schema version is unsupported");
  }
  const stringFields = [
    "client_id",
    "access_token",
    "refresh_token",
    "id_token",
    "scopes",
    "token_type",
    "status",
    "subject",
    "email",
  ];
  for (const field of stringFields) {
    if (typeof record[field] !== "string") {
      throw new SiwcAuthError("credentials schema is invalid");
    }
  }
  for (const field of ["saved_at_ms", "expires_at_ms"]) {
    if (
      typeof record[field] !== "number" ||
      !Number.isFinite(record[field]) ||
      record[field] < 0
    ) {
      throw new SiwcAuthError("credentials schema is invalid");
    }
  }
}

export async function readCredentials(credentialsPath) {
  if (typeof credentialsPath !== "string" || !credentialsPath) {
    throw new SiwcAuthError("credentialsPath is required");
  }
  let handle;
  try {
    handle = await open(
      credentialsPath,
      fsConstants.O_RDONLY | fsConstants.O_NOFOLLOW,
    );
  } catch (err) {
    if (err && err.code === "ENOENT") {
      throw new SiwcCredentialsMissingError();
    }
    if (err && err.code === "ELOOP") {
      throw new SiwcAuthError("credentials path must not be a symlink");
    }
    throw new SiwcAuthError(
      `failed to open credentials (${err?.code || "error"})`,
    );
  }
  try {
    const st = await handle.stat();
    if (!st.isFile()) {
      throw new SiwcAuthError("credentials path is not a regular file");
    }
    if ((st.mode & 0o077) !== 0) {
      throw new SiwcAuthError(
        "credentials file permissions must be 0600 (chmod 600)",
      );
    }
    let raw;
    try {
      raw = await handle.readFile({ encoding: "utf8" });
    } catch (err) {
      throw new SiwcAuthError(
        `failed to read credentials (${err?.code || "error"})`,
      );
    }
    let record;
    try {
      record = JSON.parse(raw);
    } catch {
      throw new SiwcAuthError("credentials file is not valid JSON");
    }
    assertCredentialRecord(record);
    return record;
  } finally {
    await handle.close().catch(() => {});
  }
}

async function fsyncDirBestEffort(dir) {
  let handle;
  try {
    handle = await open(dir, "r");
    await handle.sync();
  } catch {
    // Directory fsync is best effort (some filesystems do not support it).
  } finally {
    if (handle) await handle.close().catch(() => {});
  }
}

export async function writeCredentialsAtomic(credentialsPath, record) {
  if (typeof credentialsPath !== "string" || !credentialsPath) {
    throw new SiwcAuthError("credentialsPath is required");
  }
  assertCredentialRecord(record);
  const resolved = path.resolve(credentialsPath);
  const dir = path.dirname(resolved);
  await ensurePrivateDir(dir);

  try {
    const st = await lstat(resolved);
    if (st.isSymbolicLink() || !st.isFile()) {
      throw new SiwcAuthError("credentials path is not a regular file");
    }
  } catch (err) {
    if (!(err instanceof SiwcAuthError) && err.code !== "ENOENT") {
      throw new SiwcAuthError(
        `failed to inspect credentials path (${err?.code || "error"})`,
      );
    }
    if (err instanceof SiwcAuthError) throw err;
  }

  const tmpPath = path.join(
    dir,
    `.credentials.json.tmp.${process.pid}.${crypto.randomBytes(8).toString("hex")}`,
  );
  const payload = `${JSON.stringify(record, null, 2)}\n`;
  let handle;
  try {
    handle = await open(tmpPath, "wx", 0o600);
    await handle.writeFile(payload, "utf8");
    await handle.sync();
    await handle.chmod(0o600);
    await handle.close();
    handle = null;
    await rename(tmpPath, resolved);
    await fsyncDirBestEffort(dir);
  } catch (err) {
    if (handle) await handle.close().catch(() => {});
    await unlink(tmpPath).catch(() => {});
    if (err instanceof SiwcAuthError) throw err;
    throw new SiwcAuthError(
      `failed to write credentials (${err?.code || "error"})`,
    );
  }
}

export function redactSecrets(text) {
  let out = String(text ?? "");
  out = out.replace(/Bearer\s+[A-Za-z0-9._~+\/=-]+/gi, "Bearer [REDACTED]");
  out = out.replace(
    /\beyJ[A-Za-z0-9_-]{2,}\.[A-Za-z0-9_-]{2,}\.[A-Za-z0-9_-]*/g,
    "[REDACTED_JWT]",
  );
  out = out.replace(
    /\b(authorization_code|code_verifier|code_challenge|access_token|refresh_token|id_token|client_secret|token|code)(\s*["']?\s*[:=]\s*["']?)([^"'\s&,;}]+)/gi,
    "$1$2[REDACTED]",
  );
  return out;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function acquireLock(lockPath) {
  const token = crypto.randomBytes(16).toString("hex");
  const dir = path.dirname(lockPath);
  await ensurePrivateDir(dir);
  const deadline = Date.now() + LOCK_WAIT_MS;
  for (;;) {
    let handle;
    try {
      handle = await open(lockPath, "wx", 0o600);
    } catch (err) {
      if (!err || err.code !== "EEXIST") {
        throw new SiwcAuthError(
          `failed to create refresh lock (${err?.code || "error"})`,
        );
      }
      let st;
      try {
        st = await lstat(lockPath);
      } catch (statErr) {
        if (statErr && statErr.code === "ENOENT") continue;
        throw new SiwcAuthError(
          `failed to inspect refresh lock (${statErr?.code || "error"})`,
        );
      }
      if (st.isSymbolicLink() || !st.isFile()) {
        throw new SiwcAuthError("refresh lock path is not a regular file");
      }
      if (Date.now() - st.mtimeMs > LOCK_STALE_MS) {
        try {
          await unlink(lockPath);
        } catch (unlinkErr) {
          if (!unlinkErr || unlinkErr.code !== "ENOENT") {
            throw new SiwcAuthError(
              `failed to clear stale refresh lock (${unlinkErr?.code || "error"})`,
            );
          }
        }
        continue;
      }
      if (Date.now() >= deadline) {
        throw new SiwcAuthError("timed out waiting for refresh lock");
      }
      await sleep(100);
      continue;
    }
    try {
      await handle.writeFile(
        JSON.stringify({
          token,
          pid: process.pid,
          created_at_ms: Date.now(),
        }),
        "utf8",
      );
      await handle.sync();
      await handle.chmod(0o600);
      await handle.close();
      return token;
    } catch (writeErr) {
      await handle.close().catch(() => {});
      await unlink(lockPath).catch(() => {});
      throw new SiwcAuthError(
        `failed to write refresh lock (${writeErr?.code || "error"})`,
      );
    }
  }
}

async function releaseLock(lockPath, token) {
  try {
    const raw = await readFile(lockPath, "utf8");
    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch {
      return;
    }
    if (parsed && parsed.token === token) {
      await unlink(lockPath).catch(() => {});
    }
  } catch (err) {
    if (err && err.code === "ENOENT") return;
  }
}

function extractOAuthErrorCode(json) {
  if (!json || typeof json !== "object") return "";
  const candidates = [
    json.error,
    json.error && typeof json.error === "object" ? json.error.code : null,
    json.code,
    json.error && typeof json.error === "object" ? json.error.type : null,
  ];
  for (const candidate of candidates) {
    if (
      typeof candidate === "string" &&
      /^[A-Za-z0-9_.-]{1,64}$/.test(candidate)
    ) {
      return candidate;
    }
  }
  return "";
}

function sanitizeErrorCode(raw) {
  if (typeof raw !== "string") return "unknown";
  const trimmed = raw.trim();
  return /^[A-Za-z0-9_.-]{1,64}$/.test(trimmed) ? trimmed : "unknown";
}

async function postOAuthForm(endpoint, params, fetchImpl) {
  let response;
  try {
    response = await fetchImpl(endpoint, {
      method: "POST",
      headers: {
        "content-type": "application/x-www-form-urlencoded",
        accept: "application/json",
      },
      body: params.toString(),
      redirect: "error",
      signal: AbortSignal.timeout(OAUTH_TIMEOUT_MS),
    });
  } catch {
    throw new SiwcAuthError("OAuth request failed");
  }
  let text = "";
  try {
    text = await response.text();
  } catch {
    text = "";
  }
  let json = null;
  if (text) {
    try {
      json = JSON.parse(text);
    } catch {
      json = null;
    }
  }
  return {
    ok: Boolean(response.ok),
    status: Number(response.status) || 0,
    json,
  };
}

export async function discoverSiwcOidc({
  fetchImpl = fetch,
  timeoutMs = 15_000,
} = {}) {
  let response;
  try {
    response = await fetchImpl(SIWC_DISCOVERY_URL, {
      headers: { accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch {
    throw new SiwcAuthError("OIDC discovery request failed");
  }
  if (!response.ok) {
    throw new SiwcAuthError(
      `OIDC discovery failed (HTTP ${Number(response.status) || 0})`,
    );
  }
  let doc;
  try {
    doc = await response.json();
  } catch {
    throw new SiwcAuthError("OIDC discovery response is invalid");
  }
  if (!doc || typeof doc !== "object" || doc.issuer !== SIWC_ISSUER) {
    throw new SiwcAuthError("OIDC discovery issuer mismatch");
  }
  const authorizationEndpoint = validateOpenAiEndpoint(
    doc.authorization_endpoint,
    "authorization_endpoint",
  );
  const tokenEndpoint = validateOpenAiEndpoint(
    doc.token_endpoint,
    "token_endpoint",
  );
  const jwksUri = validateOpenAiEndpoint(doc.jwks_uri, "jwks_uri");
  let revocationEndpoint = null;
  if (doc.revocation_endpoint !== undefined && doc.revocation_endpoint !== null) {
    revocationEndpoint = validateOpenAiEndpoint(
      doc.revocation_endpoint,
      "revocation_endpoint",
    );
  }
  return {
    issuer: doc.issuer,
    authorizationEndpoint,
    tokenEndpoint,
    jwksUri,
    revocationEndpoint,
  };
}

async function fetchJwks(jwksUri, fetchImpl, timeoutMs = 15_000) {
  let response;
  try {
    response = await fetchImpl(jwksUri, {
      headers: { accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch {
    throw new SiwcAuthError("JWKS request failed");
  }
  if (!response.ok) {
    throw new SiwcAuthError(`JWKS request failed (HTTP ${Number(response.status) || 0})`);
  }
  let doc;
  try {
    doc = await response.json();
  } catch {
    throw new SiwcAuthError("JWKS response is invalid");
  }
  if (!doc || !Array.isArray(doc.keys) || doc.keys.length === 0) {
    throw new SiwcAuthError("JWKS response has no keys");
  }
  return doc.keys;
}

async function markReauthRequired(credentialsPath, current, nowMs) {
  const cleared = {
    ...current,
    access_token: "",
    refresh_token: "",
    id_token: "",
    expires_at_ms: 0,
    saved_at_ms: nowMs,
    status: "reauth_required",
  };
  try {
    await writeCredentialsAtomic(credentialsPath, cleared);
  } catch {
    // Best effort; callers still fail closed with SiwcReauthRequiredError.
  }
  return cleared;
}

const inFlightRefreshes = new Map();

export function refreshAccessToken(options = {}) {
  const credentialsPath = options.credentialsPath;
  if (typeof credentialsPath !== "string" || !credentialsPath) {
    return Promise.reject(new SiwcAuthError("credentialsPath is required"));
  }
  const key = `${path.resolve(credentialsPath)}::${options.force ? "forced" : "normal"}`;
  const existing = inFlightRefreshes.get(key);
  if (existing) return existing;

  const promise = (async () => {
    try {
      return await refreshAccessTokenInner(options);
    } finally {
      if (inFlightRefreshes.get(key) === promise) {
        inFlightRefreshes.delete(key);
      }
    }
  })();
  inFlightRefreshes.set(key, promise);
  return promise;
}

async function refreshAccessTokenInner({
  credentialsPath,
  fetchImpl = fetch,
  nowMs = Date.now(),
  skewMs = 300_000,
  force = false,
  lockPath,
} = {}) {
  const resolved = path.resolve(credentialsPath);
  const lock = lockPath || path.join(path.dirname(resolved), ".refresh.lock");
  const lockToken = await acquireLock(lock);
  try {
    const current = await readCredentials(resolved);
    if (current.status === "reauth_required") {
      throw new SiwcReauthRequiredError(
        "ChatGPT authorization requires sign-in again",
      );
    }
    if (!hasDirectScope(current.scopes)) {
      await markReauthRequired(resolved, current, nowMs);
      throw new SiwcReauthRequiredError(
        "ChatGPT plan usage permission is missing; sign in again",
      );
    }
    if (
      !force &&
      Number.isFinite(current.expires_at_ms) &&
      current.expires_at_ms - nowMs > skewMs &&
      typeof current.access_token === "string" &&
      current.access_token
    ) {
      return {
        accessToken: current.access_token,
        credentials: current,
        expiresAtMs: current.expires_at_ms,
        refreshed: false,
      };
    }
    if (!current.refresh_token || !current.client_id) {
      await markReauthRequired(resolved, current, nowMs);
      throw new SiwcReauthRequiredError(
        "ChatGPT refresh token is missing; sign in again",
      );
    }

    const body = new URLSearchParams({
      grant_type: "refresh_token",
      client_id: current.client_id,
      refresh_token: current.refresh_token,
      resource: SIWC_RESOURCE,
    });
    const response = await postOAuthForm(SIWC_TOKEN_ENDPOINT, body, fetchImpl);
    const errorCode = extractOAuthErrorCode(response.json);
    const errorCodeLower = errorCode.toLowerCase();

    if (!response.ok) {
      if (
        errorCodeLower.includes("invalid_grant") ||
        response.status === 400 ||
        response.status === 401
      ) {
        await markReauthRequired(resolved, current, nowMs);
        throw new SiwcReauthRequiredError(
          "ChatGPT refresh token is no longer valid; sign in again",
        );
      }
      throw new SiwcAuthError(
        `OAuth refresh failed (HTTP ${response.status}${errorCode ? `, ${errorCode}` : ""})`,
      );
    }
    if (errorCodeLower.includes("invalid_grant")) {
      await markReauthRequired(resolved, current, nowMs);
      throw new SiwcReauthRequiredError(
        "ChatGPT refresh token is no longer valid; sign in again",
      );
    }

    const json = response.json;
    if (!json || typeof json !== "object") {
      throw new SiwcAuthError("OAuth refresh response was invalid");
    }
    const accessToken = json.access_token;
    const refreshToken = json.refresh_token;
    if (typeof accessToken !== "string" || !accessToken) {
      throw new SiwcAuthError(
        "OAuth refresh response is missing access_token",
      );
    }
    if (typeof refreshToken !== "string" || !refreshToken) {
      throw new SiwcAuthError(
        "OAuth refresh response is missing a rotated refresh_token",
      );
    }

    let scopesString;
    if (typeof json.scope === "string" && json.scope.trim()) {
      let parsedScopes;
      try {
        parsedScopes = validateGrantedScopes(json.scope);
      } catch {
        await markReauthRequired(resolved, current, nowMs);
        throw new SiwcReauthRequiredError(
          "ChatGPT plan usage permission was not granted on refresh; sign in again",
        );
      }
      scopesString = parsedScopes.join(" ");
    } else {
      scopesString = current.scopes;
    }
    if (!hasDirectScope(scopesString)) {
      await markReauthRequired(resolved, current, nowMs);
      throw new SiwcReauthRequiredError(
        "ChatGPT plan usage permission is missing; sign in again",
      );
    }

    const tokenType =
      typeof json.token_type === "string" && json.token_type.trim()
        ? json.token_type.trim()
        : current.token_type || "Bearer";
    if (tokenType.toLowerCase() !== "bearer") {
      throw new SiwcAuthError(
        "OAuth refresh returned an unsupported token_type",
      );
    }
    const expiresInRaw = Number(json.expires_in);
    const expiresInSec =
      Number.isFinite(expiresInRaw) && expiresInRaw > 0
        ? expiresInRaw
        : 3600;
    const updated = {
      ...current,
      access_token: accessToken,
      refresh_token: refreshToken,
      id_token:
        typeof json.id_token === "string" && json.id_token
          ? json.id_token
          : current.id_token,
      scopes: scopesString,
      token_type: tokenType,
      saved_at_ms: nowMs,
      expires_at_ms: nowMs + expiresInSec * 1000,
      status: "active",
    };
    assertCredentialRecord(updated);
    await writeCredentialsAtomic(resolved, updated);
    return {
      accessToken,
      credentials: updated,
      expiresAtMs: updated.expires_at_ms,
      refreshed: true,
    };
  } finally {
    await releaseLock(lock, lockToken).catch(() => {});
  }
}

function validateOAuthTokenResponse(json, label) {
  if (!json || typeof json !== "object") {
    throw new SiwcAuthError(`${label} response was invalid`);
  }
  const accessToken = json.access_token;
  const refreshToken = json.refresh_token;
  const idToken = json.id_token;
  if (typeof accessToken !== "string" || !accessToken) {
    throw new SiwcAuthError(`${label} response is missing access_token`);
  }
  if (typeof refreshToken !== "string" || !refreshToken) {
    throw new SiwcAuthError(`${label} response is missing refresh_token`);
  }
  if (typeof idToken !== "string" || !idToken) {
    throw new SiwcAuthError(`${label} response is missing id_token`);
  }
  if (typeof json.scope !== "string" || !json.scope.trim()) {
    throw new SiwcAuthError(`${label} response is missing scope`);
  }
  const scopes = validateGrantedScopes(json.scope);
  const tokenType =
    typeof json.token_type === "string" && json.token_type.trim()
      ? json.token_type.trim()
      : "Bearer";
  if (tokenType.toLowerCase() !== "bearer") {
    throw new SiwcAuthError(`${label} response returned an unsupported token_type`);
  }
  const expiresInRaw = Number(json.expires_in);
  const expiresInSec =
    Number.isFinite(expiresInRaw) && expiresInRaw > 0 ? expiresInRaw : 3600;
  return {
    accessToken,
    refreshToken,
    idToken,
    scopes,
    tokenType,
    expiresInSec,
  };
}

export async function runInteractiveLogin({
  configPaths,
  agentNameHint = "iii-chatgpt",
  fetchImpl = fetch,
  timeoutMs = 300_000,
  print = (line) => process.stdout.write(`${line}\n`),
} = {}) {
  if (!configPaths || !configPaths.configDir || !configPaths.hostIdPath) {
    throw new SiwcAuthError("configPaths is required");
  }
  await ensurePrivateDir(configPaths.configDir);
  const hostId = await ensureHostId(configPaths.hostIdPath);
  const discovery = await discoverSiwcOidc({ fetchImpl });

  const pkce = createPkcePair();
  const state = crypto.randomBytes(32).toString("base64url");
  const nonce = crypto.randomBytes(32).toString("base64url");

  let settled = false;
  let server;
  const callbackPromise = new Promise((resolve, reject) => {
    server = http.createServer((req, res) => {
      const respond = (status, body) => {
        res.writeHead(status, {
          "content-type": "text/plain; charset=utf-8",
          "cache-control": "no-store",
          "connection": "close",
        });
        res.end(body);
      };
      if (req.method !== "GET") {
        respond(405, "method not allowed");
        return;
      }
      let url;
      try {
        url = new URL(req.url || "/", "http://127.0.0.1");
      } catch {
        respond(400, "bad request");
        return;
      }
      if (url.pathname !== "/auth/callback") {
        respond(404, "not found");
        return;
      }
      if (settled) {
        respond(400, "already completed");
        return;
      }
      const returnedState = url.searchParams.get("state");
      const expectedStateBuf = Buffer.from(state, "utf8");
      const returnedStateBuf =
        typeof returnedState === "string"
          ? Buffer.from(returnedState, "utf8")
          : null;
      const stateValid =
        returnedStateBuf !== null &&
        returnedStateBuf.length === expectedStateBuf.length &&
        crypto.timingSafeEqual(returnedStateBuf, expectedStateBuf);
      if (!stateValid) {
        settled = true;
        respond(400, "state mismatch");
        reject(new SiwcAuthError("authorization state mismatch"));
        return;
      }
      const error = url.searchParams.get("error");
      if (error) {
        settled = true;
        respond(400, "authorization failed; check the terminal for the sign-in result");
        reject(
          new SiwcAuthError(
            `authorization failed: ${sanitizeErrorCode(error)}`,
          ),
        );
        return;
      }
      const code = url.searchParams.get("code");
      const issuedClientId = url.searchParams.get("client_id");
      if (!code || !issuedClientId) {
        settled = true;
        respond(400, "missing code or client_id; check the terminal for the sign-in result");
        reject(
          new SiwcAuthError("authorization callback missing code or client_id"),
        );
        return;
      }
      if (
        !/^[A-Za-z0-9._-]{1,256}$/.test(issuedClientId) ||
        issuedClientId.toLowerCase() === DYNAMIC_CLIENT_ID
      ) {
        settled = true;
        respond(400, "invalid client_id; check the terminal for the sign-in result");
        reject(new SiwcAuthError("authorization callback client_id is invalid"));
        return;
      }
      settled = true;
      respond(
        200,
        "Authorization received. Check the terminal for the sign-in result.",
      );
      resolve({ code, issuedClientId });
    });
  });

  let timeoutTimer;
  try {
    await new Promise((resolve, reject) => {
      server.once("error", reject);
      server.listen(0, "127.0.0.1", resolve);
    });
    const address = server.address();
    if (
      !address ||
      typeof address === "string" ||
      address.address !== "127.0.0.1"
    ) {
      throw new SiwcAuthError("callback server did not bind to 127.0.0.1");
    }
    const redirectUri = `http://127.0.0.1:${address.port}/auth/callback`;
    const authorizeUrl = buildAuthorizeUrl({
      authorizeEndpoint: discovery.authorizationEndpoint,
      clientId: DYNAMIC_CLIENT_ID,
      hostId,
      agentNameHint,
      redirectUri,
      state,
      nonce,
      codeChallenge: pkce.challenge,
    });
    print(`Open this URL in your browser to sign in:\n${authorizeUrl}`);

    const timeoutPromise = new Promise((_, reject) => {
      timeoutTimer = setTimeout(() => {
        reject(new SiwcAuthError("login timed out waiting for the callback"));
      }, timeoutMs);
      if (typeof timeoutTimer.unref === "function") timeoutTimer.unref();
    });
    const { code, issuedClientId } = await Promise.race([
      callbackPromise,
      timeoutPromise,
    ]);

    const exchangeBody = new URLSearchParams({
      grant_type: "authorization_code",
      code,
      redirect_uri: redirectUri,
      client_id: issuedClientId,
      code_verifier: pkce.verifier,
      resource: SIWC_RESOURCE,
    });
    const exchange = await postOAuthForm(
      discovery.tokenEndpoint,
      exchangeBody,
      fetchImpl,
    );
    if (!exchange.ok) {
      const errorCode = extractOAuthErrorCode(exchange.json);
      throw new SiwcAuthError(
        `token exchange failed (HTTP ${exchange.status}${errorCode ? `, ${errorCode}` : ""})`,
      );
    }
    const tokens = validateOAuthTokenResponse(exchange.json, "token exchange");

    const jwks = await fetchJwks(discovery.jwksUri, fetchImpl);
    const nowSec = Math.floor(Date.now() / 1000);
    const verified = verifyIdToken({
      idToken: tokens.idToken,
      jwks,
      expectedIssuer: SIWC_ISSUER,
      expectedAudience: issuedClientId,
      expectedNonce: nonce,
      nowSec,
    });

    const nowMs = Date.now();
    const record = {
      version: 1,
      client_id: issuedClientId,
      access_token: tokens.accessToken,
      refresh_token: tokens.refreshToken,
      id_token: tokens.idToken,
      scopes: tokens.scopes.join(" "),
      token_type: tokens.tokenType,
      saved_at_ms: nowMs,
      expires_at_ms: nowMs + tokens.expiresInSec * 1000,
      subject: verified.sub,
      email: verified.email,
      status: "active",
    };
    assertCredentialRecord(record);
    await writeCredentialsAtomic(configPaths.credentialsPath, record);

    const summary = {
      client_id: record.client_id,
      subject: record.subject,
      expires_at: new Date(record.expires_at_ms).toISOString(),
      credentials_path: configPaths.credentialsPath,
    };
    print(redactSecrets(JSON.stringify(summary, null, 2)));
    return summary;
  } finally {
    if (timeoutTimer) clearTimeout(timeoutTimer);
    if (server && server.listening) {
      if (typeof server.closeIdleConnections === "function") {
        server.closeIdleConnections();
      }
      await new Promise((resolve) => server.close(() => resolve()));
    }
  }
}
