# Fix round report: SIWC auth callback and refresh single-flight | 2026-12-14

Implementer: Pi `commandcode/deepseek/deepseek-v4.1-flash` sub-agent (Particle free offline fallback). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, auth fix round only.

- [x] Auth fix round: `tools/iii-chatgpt/lib/siwc-auth.mjs`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-auth.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-auth-pi-report.md`

No other file touched. No settings, runtime, credential, or home config read or written as live data. No network, install, commit, push, test, selfcheck, or delegate.

## Fixes applied

1. **Forced vs normal refresh single-flight isolation:** `refreshAccessToken` now keys `inFlightRefreshes` by `${path.resolve(credentialsPath)}::${forced|normal}`. A forced 401 refresh no longer joins an in-flight non-forced cached call (and a non-forced call no longer joins a forced call). Each call still takes the exclusive `.refresh.lock`, so rotations remain serialized across modes and processes; the inner re-read inside the lock still refreshes freshness before returning.
2. **State validated before error or success:** In the `/auth/callback` handler, `state` is now validated with constant-time comparison before checking the `error` query parameter, `code`, or `client_id`. An attacker-supplied `?error=...` or success callback without a valid state is rejected as a state mismatch first.
3. **Browser does not claim completion before validation:** The callback response now says `Authorization received. Check the terminal for the sign-in result.` Token exchange, ID token verification, and credential write still happen after the callback resolves.
4. **Issued client id rejects `dynamic_agent_client`:** The callback `client_id` check rejects `dynamic_agent_client` (case-insensitive) in addition to the format check, so only an issued id is captured for token exchange.

## Deviations

None. Only `lib/siwc-auth.mjs` edited plus this report; `siwc-cli.mjs` and its offline `--selfcheck` were not modified (the single-flight selfcheck uses two non-forced calls and still shares one call).

## Checks

Not run by this implementer per instruction ("I handle static checks"; no test/selfcheck runs). Orchestrator runs `node --check tools/iii-chatgpt/lib/siwc-auth.mjs` and any review gates.
