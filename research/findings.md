# Evidence and findings

A record preserves what the instrument observed. A finding is a reviewable inference from one or more records. Anyone can cite the records and offer another interpretation. Follow the [process](README.md) to reproduce the comparison or add a counterexample.

## F01

**A detached tmux 3.8a pane returned its configured background without an attached display.** This is a point observation for [Q01.1](questions.md#q011) under [M01.1](README.md#m011). Two local repetitions agree. Independent replication on another machine remains open.

| Run | UTC start, 13 December 2026 | Default styles | Both styles set to `bg=#123456` |
| --- | --- | --- | --- |
| [E01](evidence/E01.json) | 10:02:00 | No bytes in 152.731 ms | `rgb:1212/3434/5656` in a 152.792 ms window |
| [E02](evidence/E02.json) | 10:02:01 | No bytes in 155.029 ms | `rgb:1212/3434/5656` in a 154.637 ms window |

Both pairs used macOS 27.2.1 arm64, Python 3.15.3, private PTYs and tmux reporting zero attached clients. The records contain the exact hex request and response, hints, style readback, recorder digest and restoration result. The elapsed times describe the full collection window. They do not measure reply latency.

**Derivation.** The test colour has three bytes, `12`, `34` and `56`. Repeating each byte gives `1212`, `3434` and `5656`. Both configured replies contain exactly those components. The two controls had the same request, version and attachment count. No GUI was connected to supply that colour. The [source trace](../design-docs/02-experiments.md) offers a mechanism consistent with the captures.

**Limits.** These records establish neither the colour of an attached client nor behaviour over SSH. They cannot separate the effects of the two style options or establish a universal timeout. A different tmux build, a replying control or a different configured value warrants a new paired record. Retain the original runs and compare their scope.

**Method development.** An earlier trial restored termios with TCSANOW but found the PENDIN flag changed. It failed the cleanup check and was excluded from F01. The retained trials use TCSAFLUSH on disposable PTYs and check exact restoration. This procedure is unsuitable for an application sharing a user’s live input.

**Possible uses.** A comparison report can show the two outcomes directly. A theme library can attach the sample to the pane and leave the outer display unresolved. Neither use changes the bytes or the conclusion.

## Other evidence

The [earlier lab notes](../design-docs/02-experiments.md) contain comparisons of colour detectors, nested responders, cursor movement and redraws. The [version study](../design-docs/03-paths-and-versions.md) compares source tags. These are useful starting observations with different provenance. Only E01 and E02 have retained machine-readable runs here. Recollect missing artefacts under declared methods instead of reconstructing original transcripts from summaries.
