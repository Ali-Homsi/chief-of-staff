# Running a batch on the VPS

Use this guide when a task fans out to multiple agents, processes large files or resumes after a failure. The project’s model assignments, review limits, data permissions and approval steps still apply.

## Before starting heavy work

Check the whole machine and the shared agent group. A worker's thread count only describes that worker. The narrowest limit in the group hierarchy can be lower than the capacity shown by `free` or `nproc`.

Run these checks from the task's permitted working directory. Linux reports [cgroup limits and counters](https://docs.kernel.org/admin-guide/cgroup-v2.html) per group. [Pressure stall information](https://docs.kernel.org/accounting/psi.html) shows how often work had to wait for each resource. For example, CPU `some avg10` measures the share of the last ten seconds with at least one task waiting for CPU time.

```sh
nproc
free -h
df -hT . /tmp
for resource in cpu memory io; do
    printf '%s ' "$resource"
    cat "/proc/pressure/$resource"
done
group=$(awk -F: '$1 == "0" {print $3}' /proc/self/cgroup)
while [ -n "$group" ] && [ "$group" != / ]; do
    printf '%s\n' "$group"
    for metric in memory.current memory.peak memory.high memory.max memory.events cpu.max cpu.stat; do
        path="/sys/fs/cgroup$group/$metric"
        if [ -r "$path" ]; then printf '%s ' "$metric" && cat "$path"; fi
    done
    group=$(dirname "$group")
done
```

- Look for a shared ancestor with a numeric `memory.high` or `memory.max`. Compare its current use with those limits and with host memory available. Allow room for other threads. A rise in `high` events means memory reclaim has been throttling work. A rise in `oom_kill` confirms a kill in that group. Counters are cumulative. Compare two readings before assigning a cause to this run.
- If capacity or peak cost is unknown, start with one small, useful work item. Use its peak and the current headroom to size the next wave. Count active child processes, including encoders and browsers. A quota of `max` leaves other constraints in force. If pressure is rising, defer the next heavy process while lighter work continues.
- Give each output its own working directory. Limit encoder and library threads per worker. Lock only writers to the same output. Let independent jobs overlap when their combined peaks fit. Preserve any stricter limits set by the task.
- Check where temporary files live. A [tmpfs](https://docs.kernel.org/filesystems/tmpfs.html) uses memory and can consume swap. Put large intermediate downloads, frames and logs on disk in a private, ignored directory inside the authorized run folder. Check disk space first. Scope any temporary-directory override to the child that needs it. Keep short socket paths where required. Clean up only the scratch files owned by that completed job. Preserve inputs, progress and deliverables.

## When work stalls

| Signal | Action |
|---|---|
| An assigned model reports an exhausted quota, insufficient credits or an unavailable endpoint | Stop adding work to that failing route. Keep finished results. Apply the current outage and retry rules in [section 18](RULES.md#18-every-implementation-job-follows-reposagent-rules-ali-dec-8-2026). Never change providers, select a paid route or change model settings on your own. |
| A worker times out or is interrupted | Check the run ID, outstanding processes, saved outputs and last completed item. Validate the output against the current input and revision. Resume only missing work, in smaller units. Repeat all required checks. A partial result cannot substitute for an approval or a fresh required review. |
| A bridge request is delayed or rate limited | Keep the accepted ID and check local progress under the [bridge rules](strategy/grok-bridge.md). A local timeout does not authorize another fetch. Work on complete eligible items where the workflow allows it. |
| CPU pressure rises while free memory is steady | Check how many processes and encoder threads are runnable. Reduce the next wave or its inner thread count. Avoid queuing unrelated work behind one global lock. |

Keep the handoff short. Record the input revision, completed item IDs, output paths, pending IDs, stop reason and remaining review budget in the existing private run notes. Share paths and the required evidence with the next worker. Omit unrelated logs, private text and duplicate media. Distinguish elapsed time, CPU time, memory peaks and provider usage when reporting savings.
