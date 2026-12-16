#!/usr/bin/env node
// Zero-dependency SIWC CLI for local sign-in and non-secret credential status.
// Run --selfcheck for offline contract checks (zero network, zero real credential reads).

import crypto from "node:crypto";
import { lstat, mkdtemp, readFile, rm, unlink, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import {
  DYNAMIC_CLIENT_ID,
  SIWC_DIRECT_SCOPE,
  SIWC_ISSUER,
  SIWC_RESOURCE,
  SIWC_TOKEN_ENDPOINT,
  SiwcAuthError,
  SiwcCredentialsMissingError,
  SiwcReauthRequiredError,
  buildAuthorizeUrl,
  createPkcePair,
  discoverSiwcOidc,
  ensureHostId,
  hasDirectScope,
  readCredentials,
  redactSecrets,
  refreshAccessToken,
  resolveConfigPaths,
  runInteractiveLogin,
  validateGrantedScopes,
  verifyIdToken,
  writeCredentialsAtomic,
} from "./lib/siwc-auth.mjs";

const HOST_ID_RE =
  /^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function printUsage() {
  console.error(
    [
      "Usage: node siwc-cli.mjs <command>",
      "Commands: init-host | login | status | refresh | revoke | --selfcheck",
    ].join("\n"),
  );
}

function assertSelfcheck(condition, label) {
  if (!condition) throw new Error(`selfcheck failed: ${label}`);
}

async function hostIdPresent(hostIdPath) {
  try {
    const st = await lstat(hostIdPath);
    if (st.isSymbolicLink() || !st.isFile()) return false;
    const raw = await readFile(hostIdPath, "utf8");
    return HOST_ID_RE.test(raw.trim());
  } catch {
    return false;
  }
}

async function initHostCommand() {
  const paths = resolveConfigPaths();
  const hostId = await ensureHostId(paths.hostIdPath);
  console.log(
    JSON.stringify(
      { host_id: hostId, host_id_path: paths.hostIdPath },
      null,
      2,
    ),
  );
}

async function loginCommand() {
  const paths = resolveConfigPaths();
  await runInteractiveLogin({ configPaths: paths, agentNameHint: "iii-chatgpt" });
}

async function statusCommand() {
  const paths = resolveConfigPaths();
  const hostIdOk = await hostIdPresent(paths.hostIdPath);

  let credentialsPresent = false;
  let credentialsMode = null;
  let status = "missing";
  let clientId = null;
  let expiresAtIso = null;
  let secondsRemaining = null;
  let directScope = false;

  let st = null;
  try {
    st = await lstat(paths.credentialsPath);
  } catch (err) {
    if (!err || err.code !== "ENOENT") status = "unreadable";
  }
  if (st) {
    credentialsPresent = true;
    if (st.isSymbolicLink() || !st.isFile()) {
      status = "unsafe";
    } else {
      credentialsMode = (st.mode & 0o777).toString(8).padStart(3, "0");
      try {
        const record = await readCredentials(paths.credentialsPath);
        status = record.status;
        clientId = record.client_id;
        directScope = hasDirectScope(record.scopes);
        if (record.expires_at_ms > 0) {
          expiresAtIso = new Date(record.expires_at_ms).toISOString();
          secondsRemaining = Math.max(
            0,
            Math.floor((record.expires_at_ms - Date.now()) / 1000),
          );
        }
      } catch {
        status = "unreadable";
      }
    }
  }

  console.log(
    JSON.stringify(
      {
        host_id_present: hostIdOk,
        credentials_present: credentialsPresent,
        credentials_mode: credentialsMode,
        status,
        client_id: clientId,
        expires_at_iso: expiresAtIso,
        seconds_remaining: secondsRemaining,
        has_direct_scope: directScope,
      },
      null,
      2,
    ),
  );
}

async function refreshCommand() {
  const paths = resolveConfigPaths();
  const result = await refreshAccessToken({
    credentialsPath: paths.credentialsPath,
    force: true,
  });
  console.log(
    JSON.stringify(
      {
        ok: true,
        expires_at_iso: new Date(result.expiresAtMs).toISOString(),
      },
      null,
      2,
    ),
  );
}

async function removeCredentialsFile(credentialsPath) {
  let st;
  try {
    st = await lstat(credentialsPath);
  } catch (err) {
    if (err && err.code === "ENOENT") return false;
    throw new SiwcAuthError(
      `failed to inspect credentials (${err?.code || "error"})`,
    );
  }
  if (st.isSymbolicLink() || !st.isFile()) {
    throw new SiwcAuthError("credentials path is not a regular file");
  }
  try {
    await unlink(credentialsPath);
  } catch (err) {
    if (err && err.code === "ENOENT") return false;
    throw new SiwcAuthError(
      `failed to remove credentials (${err?.code || "error"})`,
    );
  }
  return true;
}

async function revokeCommand() {
  const paths = resolveConfigPaths();
  let record = null;
  let readError = null;
  try {
    record = await readCredentials(paths.credentialsPath);
  } catch (err) {
    if (!(err instanceof SiwcCredentialsMissingError)) readError = err;
  }

  let revoked = false;
  let revokeError = null;
  if (record) {
    let token = null;
    let tokenHint = null;
    if (record.refresh_token) {
      token = record.refresh_token;
      tokenHint = "refresh_token";
    } else if (record.access_token) {
      token = record.access_token;
      tokenHint = "access_token";
    }
    if (token) {
      try {
        const discovery = await discoverSiwcOidc({});
        if (discovery.revocationEndpoint) {
          const body = new URLSearchParams({
            token,
            token_type_hint: tokenHint,
            client_id: record.client_id,
          });
          let response;
          try {
            response = await fetch(discovery.revocationEndpoint, {
              method: "POST",
              headers: {
                "content-type": "application/x-www-form-urlencoded",
                accept: "application/json",
              },
              body: body.toString(),
              redirect: "error",
              signal: AbortSignal.timeout(30_000),
            });
          } catch {
            throw new SiwcAuthError("OAuth revocation request failed");
          }
          if (!response.ok) {
            throw new SiwcAuthError(
              `OAuth revocation failed (HTTP ${Number(response.status) || 0})`,
            );
          }
          revoked = true;
        }
      } catch (err) {
        revokeError = err;
      }
    }
  }

  let removed = false;
  let removeError = null;
  try {
    removed = await removeCredentialsFile(paths.credentialsPath);
  } catch (err) {
    removeError = err;
  }

  const error = removeError || revokeError || readError;
  const output = {
    ok: !error,
    revoked,
    credentials_removed: removed,
  };
  if (error) {
    output.error = redactSecrets(error?.message || "command failed");
  }
  console.log(JSON.stringify(output, null, 2));
  return error ? 1 : 0;
}

async function runSelfcheck() {
  const rfcVerifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk";
  const rfcChallenge = crypto
    .createHash("sha256")
    .update(rfcVerifier)
    .digest("base64url");
  assertSelfcheck(
    rfcChallenge === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    "PKCE RFC 7636 S256 vector",
  );
  const pkce = createPkcePair();
  assertSelfcheck(/^[A-Za-z0-9_-]{43}$/.test(pkce.verifier), "PKCE verifier length");
  assertSelfcheck(
    crypto.createHash("sha256").update(pkce.verifier).digest("base64url") ===
      pkce.challenge,
    "PKCE challenge matches S256(verifier)",
  );
  assertSelfcheck(pkce.method === "S256", "PKCE method is S256");

  const hostId = "urn:uuid:11111111-1111-4111-8111-111111111111";
  const authorizeBase = {
    authorizeEndpoint: "https://auth.openai.com/api/accounts/authorize",
    clientId: DYNAMIC_CLIENT_ID,
    hostId,
    agentNameHint: "iii-chatgpt",
    redirectUri: "http://127.0.0.1:4567/auth/callback",
    state: "state123",
    nonce: "nonce123",
    codeChallenge: pkce.challenge,
  };
  const authorizeUrl = buildAuthorizeUrl(authorizeBase);
  const parsedAuthorize = new URL(authorizeUrl);
  assertSelfcheck(
    parsedAuthorize.origin === "https://auth.openai.com",
    "authorize URL origin",
  );
  assertSelfcheck(
    parsedAuthorize.searchParams.get("resource") === SIWC_RESOURCE,
    "authorize URL includes resource",
  );
  assertSelfcheck(
    (parsedAuthorize.searchParams.get("scope") || "")
      .split(" ")
      .includes(SIWC_DIRECT_SCOPE),
    "authorize URL includes direct plan scope",
  );
  assertSelfcheck(
    parsedAuthorize.searchParams.get("code_challenge_method") === "S256",
    "authorize URL PKCE method",
  );
  assertSelfcheck(
    parsedAuthorize.searchParams.get("ext_agent_host_id") === hostId,
    "authorize URL includes host id",
  );
  assertSelfcheck(
    parsedAuthorize.searchParams.get("redirect_uri") ===
      authorizeBase.redirectUri,
    "authorize URL redirect uri",
  );

  let localhostRejected = false;
  try {
    buildAuthorizeUrl({
      ...authorizeBase,
      redirectUri: "http://localhost:4567/auth/callback",
    });
  } catch {
    localhostRejected = true;
  }
  assertSelfcheck(localhostRejected, "localhost redirect rejected");

  let nonLoopbackRejected = false;
  try {
    buildAuthorizeUrl({
      ...authorizeBase,
      redirectUri: "http://10.0.0.1:4567/auth/callback",
    });
  } catch {
    nonLoopbackRejected = true;
  }
  assertSelfcheck(nonLoopbackRejected, "non-loopback redirect rejected");

  let missingScopeRejected = false;
  try {
    validateGrantedScopes("openid profile email offline_access");
  } catch {
    missingScopeRejected = true;
  }
  assertSelfcheck(missingScopeRejected, "missing direct scope rejected");
  assertSelfcheck(
    validateGrantedScopes(`openid ${SIWC_DIRECT_SCOPE}`).includes(
      SIWC_DIRECT_SCOPE,
    ),
    "direct scope accepted",
  );
  assertSelfcheck(
    !hasDirectScope("openid profile email"),
    "hasDirectScope false without direct scope",
  );

  const nowSec = 1_900_000_000;
  const baseClaims = {
    iss: SIWC_ISSUER,
    aud: "oaiapp_test",
    sub: "user-123",
    email: "user@example.com",
    nonce: "nonce-abc",
    iat: nowSec - 10,
    exp: nowSec + 600,
  };
  const encodeJwtPart = (obj) =>
    Buffer.from(JSON.stringify(obj)).toString("base64url");
  const signJwt = (alg, header, claims, privateKey, dsaEncoding) => {
    const input = `${encodeJwtPart(header)}.${encodeJwtPart(claims)}`;
    const signer = crypto.createSign("sha256");
    signer.update(input);
    const signOptions = dsaEncoding ? { key: privateKey, dsaEncoding } : privateKey;
    return `${input}.${signer.sign(signOptions).toString("base64url")}`;
  };

  const rsaKeys = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 });
  const rsaJwk = {
    ...rsaKeys.publicKey.export({ format: "jwk" }),
    kid: "rsa-1",
    alg: "RS256",
    use: "sig",
  };
  const rsaHeader = { alg: "RS256", typ: "JWT", kid: "rsa-1" };
  const signRs256 = (claims) =>
    signJwt("RS256", rsaHeader, claims, rsaKeys.privateKey);
  const goodToken = signRs256(baseClaims);
  const verified = verifyIdToken({
    idToken: goodToken,
    jwks: [rsaJwk],
    expectedIssuer: SIWC_ISSUER,
    expectedAudience: "oaiapp_test",
    expectedNonce: "nonce-abc",
    nowSec,
  });
  assertSelfcheck(
    verified.sub === "user-123" &&
      verified.email === "user@example.com" &&
      verified.exp === baseClaims.exp,
    "RSA ID token verify pass",
  );

  const expectVerifyFailure = (fn, label) => {
    let threw = false;
    try {
      fn();
    } catch {
      threw = true;
    }
    assertSelfcheck(threw, label);
  };
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: goodToken,
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_test",
        expectedNonce: "wrong-nonce",
        nowSec,
      }),
    "bad nonce rejected",
  );
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: goodToken,
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_other",
        expectedNonce: "nonce-abc",
        nowSec,
      }),
    "bad audience rejected",
  );
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: signRs256({ ...baseClaims, exp: nowSec }),
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_test",
        expectedNonce: "nonce-abc",
        nowSec,
      }),
    "expired token rejected",
  );
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: goodToken,
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_test",
        expectedNonce: "nonce-abc",
        nowSec: nowSec + 700,
      }),
    "expiry checked against clock",
  );
  const otherRsa = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 });
  const goodInput = goodToken.split(".").slice(0, 2).join(".");
  const wrongSig = crypto
    .createSign("sha256")
    .update(goodInput)
    .sign(otherRsa.privateKey)
    .toString("base64url");
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: `${goodInput}.${wrongSig}`,
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_test",
        expectedNonce: "nonce-abc",
        nowSec,
      }),
    "bad signature rejected",
  );
  expectVerifyFailure(
    () =>
      verifyIdToken({
        idToken: signRs256({ ...baseClaims, iss: "https://evil.example" }),
        jwks: [rsaJwk],
        expectedIssuer: SIWC_ISSUER,
        expectedAudience: "oaiapp_test",
        expectedNonce: "nonce-abc",
        nowSec,
      }),
    "bad issuer rejected",
  );

  const ecKeys = crypto.generateKeyPairSync("ec", { namedCurve: "P-256" });
  const ecJwk = {
    ...ecKeys.publicKey.export({ format: "jwk" }),
    kid: "ec-1",
    alg: "ES256",
    use: "sig",
  };
  const ecToken = signJwt(
    "ES256",
    { alg: "ES256", typ: "JWT", kid: "ec-1" },
    baseClaims,
    ecKeys.privateKey,
    "ieee-p1363",
  );
  const ecVerified = verifyIdToken({
    idToken: ecToken,
    jwks: [ecJwk],
    expectedIssuer: SIWC_ISSUER,
    expectedAudience: "oaiapp_test",
    expectedNonce: "nonce-abc",
    nowSec,
  });
  assertSelfcheck(ecVerified.sub === "user-123", "ES256 ID token verify pass");

  const redacted = redactSecrets(
    `Authorization: Bearer SECRETBEARERTOKEN id_token=${goodToken} refresh_token=REFRESH_SECRET_1 code=AUTHCODE_SECRET`,
  );
  assertSelfcheck(
    !redacted.includes("SECRETBEARERTOKEN"),
    "redact bearer token",
  );
  assertSelfcheck(!redacted.includes(goodToken), "redact JWT");
  assertSelfcheck(
    !redacted.includes("REFRESH_SECRET_1"),
    "redact refresh token",
  );
  assertSelfcheck(!redacted.includes("AUTHCODE_SECRET"), "redact auth code");

  const tempRoot = await mkdtemp(path.join(os.tmpdir(), "iii-chatgpt-selfcheck-"));
  try {
    const tempHome = path.join(tempRoot, "home");
    const paths = resolveConfigPaths({ HOME: tempHome });
    const createdHost = await ensureHostId(paths.hostIdPath);
    assertSelfcheck(
      /^urn:uuid:[0-9a-f-]{36}$/i.test(createdHost),
      "host id created",
    );
    const configDirStat = await lstat(paths.configDir);
    assertSelfcheck(
      (configDirStat.mode & 0o777) === 0o700,
      "config dir mode 0700",
    );
    const hostStat = await lstat(paths.hostIdPath);
    assertSelfcheck((hostStat.mode & 0o777) === 0o600, "host id mode 0600");
    const sameHost = await ensureHostId(paths.hostIdPath);
    assertSelfcheck(sameHost === createdHost, "host id stable across calls");

    const invalidHostPath = path.join(tempRoot, "invalid-host");
    await writeFile(invalidHostPath, "not-a-uuid\n", { mode: 0o600 });
    let invalidHostRejected = false;
    try {
      await ensureHostId(invalidHostPath);
    } catch {
      invalidHostRejected = true;
    }
    assertSelfcheck(invalidHostRejected, "invalid host id rejected");
    assertSelfcheck(
      (await readFile(invalidHostPath, "utf8")) === "not-a-uuid\n",
      "invalid host id not overwritten",
    );

    const nowMs = 1_900_000_000_000;
    const baseRecord = {
      version: 1,
      client_id: "oaiapp_test",
      access_token: "ACCESS_SECRET_1",
      refresh_token: "REFRESH_SECRET_1",
      id_token: "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ1c2VyLTEyMyJ9.c2ln",
      scopes: `openid ${SIWC_DIRECT_SCOPE}`,
      token_type: "Bearer",
      saved_at_ms: nowMs - 7_200_000,
      expires_at_ms: nowMs - 1000,
      subject: "user-123",
      email: "user@example.com",
      status: "active",
    };
    await writeCredentialsAtomic(paths.credentialsPath, baseRecord);
    const credStat = await lstat(paths.credentialsPath);
    assertSelfcheck(
      (credStat.mode & 0o777) === 0o600,
      "credentials file mode 0600",
    );
    const readBack = await readCredentials(paths.credentialsPath);
    assertSelfcheck(
      readBack.client_id === "oaiapp_test" &&
        readBack.access_token === "ACCESS_SECRET_1",
      "credentials atomic write/re-read",
    );

    let refreshCalls = 0;
    const fakeRefresh = async (endpoint, options) => {
      refreshCalls += 1;
      assertSelfcheck(endpoint === SIWC_TOKEN_ENDPOINT, "refresh endpoint");
      assertSelfcheck(options.method === "POST", "refresh method");
      const body = new URLSearchParams(options.body);
      assertSelfcheck(
        body.get("grant_type") === "refresh_token",
        "refresh grant_type",
      );
      assertSelfcheck(body.get("client_id") === "oaiapp_test", "refresh client_id");
      assertSelfcheck(
        body.get("refresh_token") === "REFRESH_SECRET_1",
        "refresh_token sent",
      );
      assertSelfcheck(body.get("resource") === SIWC_RESOURCE, "refresh resource sent");
      assertSelfcheck(body.get("scope") === null, "refresh omits scope");
      return {
        ok: true,
        status: 200,
        text: async () =>
          JSON.stringify({
            access_token: "ACCESS_SECRET_2",
            refresh_token: "REFRESH_SECRET_2",
            token_type: "Bearer",
            expires_in: 3600,
            scope: `openid ${SIWC_DIRECT_SCOPE}`,
          }),
      };
    };
    const [firstRefresh, secondRefresh] = await Promise.all([
      refreshAccessToken({
        credentialsPath: paths.credentialsPath,
        fetchImpl: fakeRefresh,
        nowMs,
      }),
      refreshAccessToken({
        credentialsPath: paths.credentialsPath,
        fetchImpl: fakeRefresh,
        nowMs,
      }),
    ]);
    assertSelfcheck(refreshCalls === 1, "in-process single-flight refresh");
    assertSelfcheck(
      firstRefresh.accessToken === "ACCESS_SECRET_2" &&
        secondRefresh.accessToken === "ACCESS_SECRET_2",
      "refresh returns new access token",
    );
    const rotated = await readCredentials(paths.credentialsPath);
    assertSelfcheck(
      rotated.refresh_token === "REFRESH_SECRET_2" &&
        rotated.access_token === "ACCESS_SECRET_2" &&
        rotated.status === "active",
      "rotated tokens persisted before resolve",
    );
    const rotatedStat = await lstat(paths.credentialsPath);
    assertSelfcheck(
      (rotatedStat.mode & 0o777) === 0o600,
      "rotated credentials mode 0600",
    );
    const lockAfterRefresh = await lstat(paths.lockPath).catch(() => null);
    assertSelfcheck(lockAfterRefresh === null, "refresh lock released");

    const reused = await refreshAccessToken({
      credentialsPath: paths.credentialsPath,
      fetchImpl: fakeRefresh,
      nowMs: nowMs + 1000,
    });
    assertSelfcheck(
      reused.refreshed === false &&
        reused.accessToken === "ACCESS_SECRET_2" &&
        refreshCalls === 1,
      "fresh token reused without refresh",
    );

    const invalidGrantFetch = async () => ({
      ok: false,
      status: 400,
      text: async () => JSON.stringify({ error: "invalid_grant" }),
    });
    let reauthError = null;
    try {
      await refreshAccessToken({
        credentialsPath: paths.credentialsPath,
        fetchImpl: invalidGrantFetch,
        nowMs: nowMs + 2000,
        force: true,
      });
    } catch (err) {
      reauthError = err;
    }
    assertSelfcheck(
      reauthError instanceof SiwcReauthRequiredError,
      "invalid_grant throws SiwcReauthRequiredError",
    );
    assertSelfcheck(
      !String(reauthError.message).includes("REFRESH_SECRET_2") &&
        !String(reauthError.message).includes("ACCESS_SECRET_2"),
      "reauth error contains no tokens",
    );
    const marked = await readCredentials(paths.credentialsPath);
    assertSelfcheck(
      marked.status === "reauth_required" &&
        marked.access_token === "" &&
        marked.refresh_token === "",
      "reauth_required persisted atomically",
    );
    const lockAfterReauth = await lstat(paths.lockPath).catch(() => null);
    assertSelfcheck(lockAfterReauth === null, "lock released after reauth");
  } finally {
    await rm(tempRoot, { recursive: true, force: true });
  }
}

async function main(argv) {
  if (argv.length === 1 && argv[0] === "--selfcheck") {
    await runSelfcheck();
    console.log("selfcheck ok");
    return 0;
  }
  if (argv.length === 0) {
    printUsage();
    return 2;
  }
  const [command, ...rest] = argv;
  if (command === "--help" || command === "-h") {
    printUsage();
    return 0;
  }
  if (
    !["init-host", "login", "status", "refresh", "revoke"].includes(command)
  ) {
    printUsage();
    return 2;
  }
  if (rest.length > 0) {
    console.error("error: unexpected arguments");
    return 2;
  }

  if (command === "init-host") {
    await initHostCommand();
    return 0;
  }
  if (command === "login") {
    await loginCommand();
    return 0;
  }
  if (command === "status") {
    await statusCommand();
    return 0;
  }
  if (command === "refresh") {
    await refreshCommand();
    return 0;
  }
  return revokeCommand();
}

try {
  const exitCode = await main(process.argv.slice(2));
  if (exitCode) process.exitCode = exitCode;
} catch (err) {
  console.error(`error: ${redactSecrets(err?.message || "command failed")}`);
  process.exitCode = 1;
}
