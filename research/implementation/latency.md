# C2.5 · Session cost and first useful output

## M06.4 · Serial public-owner latency comparison

The caller needs a first useful write before it knows whether an exchange will complete. Keep caller result time, request to reply time, deliberate hold, frame close, successor input and independently sampled paint as separate observations.

E52 measures the installed public `createCoordinator` export against a controlled artificial `ProbeHost`. Its nine conditions each have ten serial trials: prompt response, a response after 180 ms, a response after 220 ms, silence, host decline, pending write, held frame, two shared subscribers, and two independent requests. The controlled responder is not a terminal or network. The first `READY` write is a harness sink marker. It does not measure CLI rendering. Timer outcomes near a deadline are retained as observed.

The collector records raw request and reply frames, `ProbeResult.timing`, event timestamps from `performance.now()`, caller sink bytes, the exact paste payload, actual successor bytes from the public `createFramer`, package and coordinator digests, and cleanup state. Shared subscribers run concurrently. Independent requests also run concurrently. Reply flight quantiles use one timing pair per committed response. Caller result quantiles include timeout outcomes. Timeout latency is censored from reply latency.

### Results

E52 used the Node 26 archive from [57b54d4](https://github.com/promptctl/terminal-capabilities/commit/57b54d4), SHA-256 `4561ce04a4a56a7d4ccaaec11e9948c7b484e8b78009317b5b45c0493816ad33`. The final reviewed package is [verified separately](C2.md#installed-package-verification). The trial records the exact coordinator digest.

Keep 200 ms as a configurable initial budget. It admitted the measured warm endpoints, yet a stalled frame can miss it without any network delay. Keep the first write independent and preserve unresolved reply ownership on every timeout.

E52 used installed package 0.13.0. The prompt cohort returned replies in all ten trials with caller result p50 1.354 ms and p95 2.092 ms. Its reply flight p50 was 1.314 ms and p95 1.600 ms. The 180 ms cohort returned ten replies with caller result p50 181.333 ms and p95 183.288 ms. The 220 ms cohort returned ten timeouts near 201.136 ms p50 and 202.441 ms p95. All ten late replies reached the successor. Silence and pending writes each timed out ten times. Host decline skipped ten times without writing a request. The held frame cohort returned ten replies after close near 181.606 ms p50. Shared subscribers produced ten requests for twenty replies to subscribers. Independent requests produced twenty requests and twenty replies.

All 90 successor controls passed. They preserved `a`, the complete bracketed paste, `b`, any unclaimed late reply in its observed position, and `NEXT`. Cleanup showed no active claim, timer, pending frame or paste state.

These short times describe this installed package, the Node event loop and the controlled responder. They do not estimate real host delays or a network tail. The synthetic first write was an in-process sink operation.

### Existing measured controls

E11's 20 direct PTY exchanges had 0.005667 ms median and 0.010209 ms p95. Its 20 same-host AsyncSSH PTY exchanges had 0.245750 ms median and 0.367625 ms p95. Neither had a miss over 200 ms. E12's headless xterm.js parser emitted CPR before synchronized-frame close in both baseline and update controls.

E17 measured Crossterm at 3.977–4.420 ms outside the WezTerm synchronized frame and about 2001 ms inside it. E18 measured 3.666 ms prompt delivery and 331.241 ms under a deliberate 326.645 ms relay hold. E19 measured 4.694 ms with echo and 4.089 ms without echo. These are separate runs and clocks. E31c records Ink caller, relay, response, frame and calibrated first screen sample intervals on its direct and same-host SSH paths. Its first positive sample is an upper bound on paint time. The input and paint records remain independent of E52's simulated host timings.

### Replay and collection

Replay E52 and its counterexamples from the repository root:

```sh
python3 -B -I research/implementation/latency_read.py research/evidence/E52.json
python3 -B research/implementation/test_latency.py
```

Replay the retained source records independently:

```sh
python3 -I research/read_delivery.py research/evidence/E11.json
python3 -I research/read_sync.py research/evidence/E12.json
python3 -IB research/read_native.py research/evidence/E17.json
python3 -IB research/read_ink.py research/evidence/E18.json
python3 -IB research/read_ink.py research/evidence/E19.json
python3 -I research/foundations/input/read.py research/foundations/input/E31c.json
```

Collect with the verified installed package root and a new, unused evidence destination:

```sh
node research/implementation/latency.mjs /absolute/path/to/installed/terminal-capabilities research/evidence/E52-next.json
```

The reader verifies each E52 source digest. E11's existing reader rederives its local and same-host SSH distributions. E12's existing reader checks parser emission against frame close. E17–E19 and E31c remain scoped to their recorded application, host and paint observations.
