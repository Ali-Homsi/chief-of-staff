# Slice S1 report: SIWC auth core and zero-dependency CLI | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S1 only.

- [x] S1 `tools/iii-chatgpt/package.json`, `tools/iii-chatgpt/lib/siwc-auth.mjs`, `tools/iii-chatgpt/siwc-cli.mjs`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/package.json`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-auth.mjs`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/siwc-cli.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s1-pi-report.md`

No other file touched. No settings, runtime, credential, or home config read or written. No network, install, commit, push, or delegate.

## What was implemented

`package.json`: ESM (`"type": "module"`), Node `>=22.0.0`, single runtime dependency `iii-sdk: 0.28.0`. Not installed in S1.

`lib/siwc-auth.mjs` (Node v22 built-ins only, zero `iii-sdk` import):

- Constants: issuer, resource, scopes, dynamic client id, OpenAI endpoints, direct plan scope.
- `resolveConfigPaths`, `hasDirectScope`, `validateGrantedScopes` (requires `chatgpt.tokens.use.direct`), `createPkcePair` (32-byte base64url verifier, S256 challenge).
- `buildAuthorizeUrl`: strict `http://127.0.0.1:<port>/auth/callback`, rejects `localhost` and non-loopback hosts; includes `resource`, scope, host id, agent name hint, PKCE, state, nonce.
- `verifyIdToken`: RS256 and ES256 via `node:crypto` against JWKS, alg allowlist, `kid`, issuer, audience, expiry, nonce, subject checks.
- `ensureHostId`: validates existing `urn:uuid:<v4>`, refuses invalid/symlink targets, creates atomically via mode-`0600` temp + `link` (no overwrite) inside `0700` dir, secures existing mode to `0600`.
- `readCredentials` / `writeCredentialsAtomic`: schema validation, `O_NOFOLLOW`, rejects symlink/non-regular/too-open files, atomic temp + `fsync` + `chmod 0600` + `rename` + directory fsync, refuses unsafe overwrites.
- `refreshAccessToken`: in-process single-flight map plus exclusive lockfile (`wx`, stale recovery, token-verified release), re-read inside lock, freshness skew 300s, POST `grant_type=refresh_token` with `client_id`, `refresh_token`, `resource` and no `scope`, requires rotated refresh token and plan scope, persists before resolve; 400/401 or `invalid_grant` marks `reauth_required`, clears tokens atomically, throws typed `SiwcReauthRequiredError` with no token strings.
- `runInteractiveLogin`: loopback-only ephemeral callback server, state check, captures issued `client_id`, code exchange includes `resource` and no client secret, requires granted direct scope, verifies ID token via live JWKS, persists `0600`, prints only authorize URL and non-secret summary (`client_id`, `subject`, `expires_at`, `credentials_path`).
- `discoverSiwcOidc`: validates issuer and OpenAI HTTPS endpoints; revocation endpoint when present.
- `redactSecrets`: strips Bearer values, JWTs, and token/code key-value patterns.

`siwc-cli.mjs` (zero npm dependencies, imports only local lib and built-ins):

- `init-host`, `login`, `status` (metadata JSON only, no tokens or raw file), `refresh` (forced refresh, prints non-secret expiry only), `revoke` (discovery revocation endpoint when configured, then removes local credentials safe against symlinks; reports sanitized error only).
- `--selfcheck`: offline assertions for RFC 7636 S256 vector, PKCE pair, authorize URL resource/scope/loopback checks, localhost/non-loopback rejection, scope check, local RSA and EC JWK signing plus `verifyIdToken` pass and bad nonce/audience/expiry/signature/issuer fails, `redactSecrets`, temp-dir host-id and credentials mode/atomic roundtrip, single-flight refresh with fake fetch, refresh request includes `resource` and omits `scope`, rotated token persisted, lock released, fresh token reuse, `invalid_grant` marks reauth and leaks no tokens. No network, no real credential reads.

## Overrides applied

- `resource=https://api.openai.com/v1` sent in both authorization-code exchange and refresh-token request.
- ID token issuer, audience, nonce, expiry, signature verified before persistence.
- Plan usage permission enforced: granted `chatgpt.tokens.use.direct` required at login, refresh, and stored-credential use; missing scope fails closed to reauth.
- Only official dedicated user-consent loopback flow coded; no real auth action run.
- Unsafe overwrites blocked (symlink/non-regular rejection, atomic no-overwrite host-id, atomic credential replace, lock ownership check); errors and output never include raw token values or raw response bodies.

## Static checks and selfcheck

Not run by this implementer per instruction: implementer runs no shell static checks and no selfcheck, including `--selfcheck`. Orchestrator runs:

- `node --check tools/iii-chatgpt/lib/siwc-auth.mjs`
- `node --check tools/iii-chatgpt/siwc-cli.mjs`
- `jq empty tools/iii-chatgpt/package.json`
- `node tools/iii-chatgpt/siwc-cli.mjs --selfcheck`

Policy grep terms were checked by reading the written files: no banned backend path, codepath, bind-all address, or raw token literals present in `tools/iii-chatgpt/`.

## Deviations

None. No other slice files created; no `npm install`; no test run.
