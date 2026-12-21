# Reading defaults before the first prompt

[Q01.4](../questions.md#q014) asks whether a short CLI can select a theme without acquiring an input dispatcher of its own. [D6.1](D6.1.md) and [D6.2](D6.2.md) already cover an attributed session and updates. A one-call CLI can see a reply on its stream. It cannot identify the responding layer.

## Policy and practice

[Termenv](https://github.com/muesli/termenv/blob/368a3572b8146cc038b3f240da6792003d7e42c5/termenv_unix.go#L78-L118) asks for defaults and falls back to the first and last COLORFGBG fields. [Pi](https://github.com/earendil-works/pi/blob/aaf8155f3761760cc1b475c1c37e5f8382572de0/packages/coding-agent/src/modes/interactive/theme/theme.ts#L608-L636) treats 0–6 and 8 as dark and other basic indices as light. We use those hints when OSC 11 supplies no background. Only the boolean defaults to dark. A reported RGB uses the session brightness calculation before rounding for hex. The 100 ms shared wait is a startup policy. It does not guarantee reply delivery or bound OS scheduling.

## Pilot and first comparison

[E119](../evidence/E119.json) retained the completed PTY arms. The second private terminal reference failed the input grammar before the application ran. The excluded bytes cannot tell us why. E119 used the E120 package. The [earlier instruments](https://github.com/promptctl/terminal-capabilities/tree/2b00e787dfe6e1552d5940cc4a5b85d5e7fefed3/research/implementation) preserve the M01.5 protocol. [M01.5](../comparisons.md#q014--m015) reused the established cursor warmup and ST-terminated reference queries. Both [E120](../evidence/E120.json) and [E121](../evidence/E121.json) captured the PTY replies and expected next line. The installed call in E120 also agreed with both independent kitty controls. In these first runs only the cases with a successor held the child at the handoff. An exiting process could have repaired an input mode in the other cases.

| Node | 0.35.0 candidate archive SHA-256 | Record |
| --- | --- | --- |
| v26.15.0 | `e74b40e87af25b74efbd88d8c49323c478571ae6c30e142fdf67b2f154eb0658` | E120 |
| v20.20.2 | `dca2bfa21d6d39a45f3d28069dfb8f53d61526fbe38f17153514969dcc43d39d` | E121 |

## What the next reader saw

[M01.6](../comparisons.md#q014--m016) held each child open until the external observer checked its terminal settings. [E122](../evidence/E122.json) and [E123](../evidence/E123.json) used the same [installed caller](simple.mjs). The [parent](simple.py) began with a canonical, echoing PTY. It observed the query bytes before injecting any synthetic answer. All children restored their settings before exit and exited without a forced stop.

| Condition | Application result | External observation |
| --- | --- | --- |
| Background first, keys interleaved, 7;0 hint | #112233 on #ffffff, light from OSC 11 | Both requests. Plain data listener got `ABCNEXT\n` once |
| Foreground alone, 0;15 hint | #112233, no background RGB, light from COLORFGBG | Both requests. No further write |
| Silent, then repeat on the same stream | Both RGB unknown. The retry reported unresolved replies | One pair of requests in total. The old OSC 11 frame reached the next listener before `NEXT\n` |
| Boolean with white response | false | Only OSC 11 |
| Existing reader or redirected input or output | Environment hint only | No queries. Reader remained attached. Piped input delivered `NEXT\n`, redirected output stayed empty |

On macOS 27.3 arm64, private direct kitty 0.51.1 reported #e8d8c8 on #112233, matching its configured pair and both independent reads. The installed call selected dark in 6.12 ms. On the controlled PTYs the two-reply calls took 5.12 and 7.14 ms. The partial and silent calls took 104.42–107.12 ms, including setup and timer delivery. These are individual observations. No latency distribution or cross-platform claim follows.

A released stream can still get an old answer. A process that needs to inspect every key should keep its own dispatcher. Matching reply-shaped input outside a marked paste is indistinguishable from a real response. The startup assumption is exclusive use of a foreground pair with clean history. The tests cover the same Node stream in one package instance. Reopening a descriptor or changing clients needs separate evidence. A palette hint establishes neither RGB nor visible contrast.

## Reproduce

From a clean checkout replay the archived measurements with no terminal. The reader checks the package receipts, controls and instrument revisions. The first failed reference is excluded. Altered answers, lost keys, extra output and invalid controls have separate tests.

```sh
python3 -IB research/implementation/simple_read.py
python3 -B -m unittest discover -s research/implementation -p test_simple.py
python3 -IB research/report.py
```

For a fresh collection on the same macOS setup, install dependencies with `npm ci`, select each Node build and run `npm run test:packed -- --simple /tmp/new-record.json` with a new filename each time. Node 26 requires /Applications/kitty.app and tmux on PATH for the shared launcher. The PTYs use only fixture data. The private window has its own temporary home. No user terminal is sampled.

| Node | 0.35.0 archive SHA-256 | Record |
| --- | --- | --- |
| v26.15.0 | `4b7cf73952102f58514ff9f9ee8cdd91afd9f8e1966d718c5777d73676a370db` | E122 |
| v20.20.2 | `08ea5780806cd8433a202fda236e9cd7129e8fcbda9718507fccdccd17ffacf7` | E123 |

Each Node build passed 329 tests, the installed strict TypeScript example and Chrome 159.0.8154.108. The decompressed package tar streams matched. The browser retained the import guard and ran the convenience calls without a process object.

## Release check

After review, the library reserves input before listener registration and verifies that restoration actually requeued held bytes. It checks the common deadline immediately before each write. The same M01.6 comparison on the revised package repeated the outcomes above. On the private terminal the call took 5.47 ms. [E124](../evidence/E124.json) and [E125](../evidence/E125.json) each exercised seven PTY cases.

| Node | 0.35.0 candidate archive SHA-256 | Record |
| --- | --- | --- |
| v26.15.0 | `fbc4f9cc573ef3d9efd849b78a7724f7cd3d8f2442a1a861ab53bfec784f236b` | E124 |
| v20.20.2 | `7a55d90baba705b8d5b9f9123fa32e38aae5d58aa7d34e29b15587fe2cdd4d75` | E125 |

All 333 tests passed on each build. Both packed installs passed the TypeScript and Chrome 159.0.8154.108 checks. The uncompressed archives matched. Unit tests force deadline expiry during registration, reentrant borrowing, errors after timeout, failed restoration and a reader discarding held bytes.

### Final archives

The last revision treats a refused data listener like any other failed acquisition. The application can still use the hint. The expanded registration test, all 333 package tests per Node build, strict installed example, Chrome check and M01.6 arms passed. The uncompressed tar streams matched. [E126](../evidence/E126.json) took 5.42 ms in kitty. [E127](../evidence/E127.json) also verified the handoff on Node 20.

| Node | 0.35.0 archive SHA-256 | Record |
| --- | --- | --- |
| v26.15.0 | `b031e6a2a40ebbbb8dd0048cfde66ec18fe6d4ea4b0eb0b4fa6176dae469d08f` | E126 |
| v20.20.2 | `0e22b47cea52a6adac7902ed95a1f29be5c106db6923ddc266682bcb7b3c4c7c` | E127 |
