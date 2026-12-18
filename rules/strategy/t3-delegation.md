# T3 delegation playbook (DeepSeek V4.1 Flash via Command Code)

Use this for writing and visual jobs that do not need Grok Bot tools. Goal: spend Ali's Grok usage on the parts only we can do.

## Access

From the shared box. If ssh times out, run `/workspace/tailscale-state/ensure-tailscale.sh` first.

    ssh xvps    # tailnet 100.64.0.3:52222, user xcreation

Non-login PATH does not include t3. Always export it after ssh:

    export PATH="$HOME/.local/bin:$PATH"
    # t3 v0.1.7 lives at ~/.t3/runtime/versions/0.1.7/t3

A server is already running: `t3 serve --host 100.64.0.3 --port 3773 /home/xcreation/Repos`. Check with `pgrep -af 't3 serve'`. Do not start another, do not run `t3 up` or `--tailscale-serve`, do not bind anything else, do not tunnel or expose this port (or the dashboard on `:3090`).

## Provider and model (pass both every time)

- Provider instance id: `pi`
- Model slug: `commandcode/deepseek/deepseek-v4.1-flash`

Confirm after a run with `t3 thread show --json THREAD` (`thread.providerInstanceId` and `thread.model`). Do not trust the model to name itself.

## Project and files (non-code jobs)

Use the existing **t3briefs** project, not x-creation, and do not pass `--worktree`.

- Project path: `/home/xcreation/t3briefs`
- Project id: `cb0206bc-cb01-4374-b32a-41b454220101`
- If it is ever missing: `t3 project add --title t3briefs /home/xcreation/t3briefs`

Convention:

    /home/xcreation/t3briefs/<bot>/<job>/brief.md
    /home/xcreation/t3briefs/<bot>/<job>/out/          # agent writes results here

`<bot>` examples: `x-writer`, `x-visual-studio`, `chief-of-staff`. Write a brief that names exact output paths, forbids other directories and worktrees, and tells the agent to stop when the files exist. Do not ask the agent a question; `--wait` exits 2 if it waits for an answer.

## Start, wait, follow up, read

One long blocking wait. No polling loops.

```bash
JOB=/home/xcreation/t3briefs/<bot>/<job>
mkdir -p "$JOB/out"
# write $JOB/brief.md first (scp or a heredoc)

t3 thread start \
  --provider pi \
  --model commandcode/deepseek/deepseek-v4.1-flash \
  --title "<job>" \
  --wait --json \
  /home/xcreation/t3briefs \
  "Read $JOB/brief.md and do exactly what it says." \
  > "$JOB/out/t3-start.json" 2> "$JOB/out/t3-start.err"
# exit 0 = done, 1 = run failed, 2 = agent is waiting for an answer

# Follow-up (threadId is in t3-start.json). For a long message, pass - and stdin.
t3 thread send --wait --json THREADID "your follow-up"

t3 thread show --json --messages 8 THREADID
t3 thread list --project /home/xcreation/t3briefs --json
```

Suggested remote wait: wrap `t3 thread start` in `timeout 600` for a short job, longer for a big visual batch. From the box, use one ssh command with a long block_until_ms (or timeout) rather than repeated `thread show` polls.

## Copy results back

    scp xvps:/home/xcreation/t3briefs/<bot>/<job>/out/* /workspace/<dest>/
    scp xvps:/home/xcreation/t3briefs/<bot>/<job>/out/hooks.md /workspace/<dest>/hooks.md

`Host xvps` in `~/.ssh/config` already sets the tailnet host, port, user, and key.

## Visual jobs (charts / PNGs)

Feasible and cheap: DeepSeek writes HTML, Chrome renders a PNG on xvps. matplotlib is not installed; do not pip-install unless a job truly needs it. PIL is available. Color emoji works in Chrome via Noto Color Emoji. Also installed: DejaVu Sans/Serif/Mono, Liberation Sans/Mono, many Noto Sans families.

Verified command:

    google-chrome --headless=new --disable-gpu --no-sandbox \
      --window-size=1080,1080 \
      --screenshot=/home/xcreation/t3briefs/<bot>/<job>/out/chart.png \
      file:///home/xcreation/t3briefs/<bot>/<job>/out/chart.html

Put that command and the output paths in the brief. After the PNG is back on the box, keep the usual in-bot `media` upload and dashboard push.

## Reply drafting

For Chief of Staff cold reply redrafts, follow RULES.md section 9. Pin each rewrite and retry to Pi with `commandcode/deepseek/deepseek-v4.1-flash`. Hold a failed redraft. The in-bot fallback below does not apply to these rewrites.

Mandatory first step, every time, before starting a T3 reply-draft thread: run the box script that rebuilds the rule pack and copies it to xvps if the source hash changed.

    /workspace/x-growth/reply-bot/sync-rules-to-xvps.sh

Do not skip this even if you ran it earlier in the day. The script is cheap and idempotent: it rebuilds the local pack, then skips ssh/scp when the source hash matches the last successful sync. Use `--force` only if the remote file was deleted. The pack lives at `~/x-growth-rules/reply-rules.md` on xvps, not under any x-creation secret dir.

The T3 prompt must start with:

    Read ~/x-growth-rules/reply-rules.md in full and follow every rule.

Then pass the post text, the author, and the existing replies (for tone; never echo them). Ask for JSON drafts with a `type` tag on each item (`number`, `example`, `missing step`, `respectful disagree`, `question`, `one-liner`). Write the brief under t3briefs as usual, name the output path (for example `$JOB/out/drafts.json`), and lint on the box with `python3 /workspace/x-growth/reply-bot/lint-drafts.py` before any dashboard push. DeepSeek still must not post, reply, quote, like, or DM, and must not run `drop`.

## Keep doing in-bot (do not delegate)

- X API reads and usage accounting
- SendToAgent / teammate handoffs
- Dashboard `drop` and `media` ssh pushes
- Anything that needs Grok Bot connectors, memory, transcripts, or Ali-facing messages

## Safety (xvps)

- Tailnet IP only. No exit node unless Ali asks.
- Never print or store secrets, including COMMANDCODE_API_KEY, GEMINI_API_KEY, DTK_API_KEY, webhook secrets, or anything under `~/.config/x-creation/`, `~/.local/share/x-creation/`, `~/.pi/agent/models.json`, `~/.config/deploy`.
- No deploy, no x-web restart, no live x.db migration.
- Read `~/Repos/x-creation/AGENTS.md` before touching that repo. For code jobs in a repo, use that repo's existing T3 project; still do not create a worktree for a writing or chart job.
- Other T3 threads may be running. Use the t3briefs project for bot scratch work. Do not message, stop, or change someone else's thread.

## Hang rule (Dec 1, 2026)
Command Code sometimes accepts a request and never streams back (pi idle in epoll, no session jsonl). If a T3 thread has no session output after 120s, treat it as hung: SIGTERM its pi child (only ones you started), mark it failed, and do the work in-bot instead. Never wait past 120s with no output. Thinking level for provider pi can be set only via t3_thread_launch modelSelection.options [{id:"thinking", value:"low"}]; the CLI has no flag (untested whether Command Code honors low/off).
