# C2.5 · Session cost and first useful output

## M06.4 · Serial public-owner latency comparison

### Question and scope

Under Q01.1, Q05.1 and Q06.1, what time does a caller spend before its first useful write, what does a bounded observation complete or time out, and what input reaches the next owner? Keep the caller's elapsed time distinct from host response delay, frame ordering, relay time and independently observed paint. The measured cohort exercises the installed public `createCoordinator` entry with a controlled artificial host. It is a repeatable process-level measurement of this package build and harness, not a terminal, network or paint measurement.

The retained real observations remain separate: E11 measures 20 warm direct and same-host SSH PTY exchanges; E12 measures xterm.js parser emission around synchronized-frame close; E17–E19 measure their named WezTerm/Crossterm and Ink/PTY cases; E31c measures its Ink/Kitty direct and same-host SSH schedules and first positive screen samples. Do not combine their raw durations or report them as one population. A first positive calibrated screen sample is an upper bound on paint time. A hidden or uncalibrated surface supplies no paint bound.

### Installed subject and inputs

The collector accepts an absolute installed package root as its command-line subject and loads that package's public entry. It must not build, rewrite or read the checkout's `src` or `dist` as the measured package. Record the resolved public entry digest, package version, Node version, OS/architecture, collector digest, query/reply bytes and all condition settings. Write to a destination that does not already exist.

Use `performance.now()` for elapsed measurements within the collector process. Trials run serially, ten trials per condition, with no worker pool or busy loop. Each trial records ordered event stamps and payloads. A fixed `READY` marker written by the harness before subscribing is the synthetic caller's first useful write; completion output is separately stamped after the caller receives the coordinator result. State explicitly that this marker measures the harness's caller boundary, not a UI paint.

### Conditions

Keep the Query, coordinator, host readiness and route fixed except for the named change. Run ten serial trials of each:

1. **Prompt reply:** one response released as soon as the host accepts the query.
2. **Near-deadline reply:** response released after an induced 180 ms host hold with the default 200 ms budget.
3. **After-deadline reply:** response released after an induced 220 ms hold. Retain the coordinator timeout, late frame and the actual bytes subsequently observed by the successor.
4. **Silence:** accept the query and supply no response through the deadline and bounded post-deadline observation.
5. **Host decline:** host declines before committing query bytes; retain the result and verify no request was sent.
6. **Stuck/pending writer:** accept subscription but leave the queued write pending through the deadline; record whether the coordinator times out and whether any query was committed.
7. **Open frame:** accept the query, open a synchronized frame before response release, and hold the response until the explicit frame-close event. Record whether completion preceded or followed close.
8. **Shared request:** two subscribers request the identical Query; record caller results, committed request count and response count.
9. **Independent requests:** submit two different Queries to the same host serially; record each committed request and completion separately.

The 180 ms, 200 ms and 220 ms boundaries are controlled settings, not predictions about real terminals. A timer callback and a completion may race near a deadline; retain the observed ordering and outcome, including any result that differs from the expected condition. Exact deadline/interleaving assertions use the separately controlled fake-clock checks and are not included in elapsed distributions.

### Ordered observations and interpretation

Record, when observed: trial start; READY write; subscription; host claim; write begin; complete request commit; induced hold start/end; reply generation and release; frame open/close; coordinator result; completion write; each successor read and its bytes; timeout; cleanup. Include raw request/reply bytes and paste bytes in order. A timeout is censored latency, not a duration equal to the budget. Report completed latency distributions apart from counts of timeouts, late responses, responses after owner handoff, declined probes and absent replies. Calculate nearest-rank p50 and p95 and sample counts separately for each condition. Report round trips as committed request/reply pairs, not subscriber count.

Cleanup records must show coordinator close, all scheduled handles retired, artificial host stopped, successor read completed or explicitly unobserved, and child/process exit if used. A control failure withdraws only the comparison that depends on it. No invented event timestamps or boolean claims: an event not observed is represented as unobserved.

### Challenge and limits

The offline reader must interpret retained real outcomes and E52's synthetic cohort without conflating their clocks or subjects. A copied valid trial whose delay or response outcome changes must change its interpretation. A copy with a broken package digest, request ordering, expected reply, deadline control or cleanup must withdraw the affected comparison. Preserve raw trials so surprising outcomes are inspectable. The records do not estimate natural delay frequency, a WAN tail, general application startup, or GUI paint time.

### Replay and fresh capture

Offline replay uses the named installed package's original E11, E12 and E31c readers and the C2.5 reader for E52. Fresh collection takes an absolute path to a previously installed package root and a new evidence destination. The exact command line and package resolution are retained in the resulting evidence record; no source build or network connection is part of collection.
