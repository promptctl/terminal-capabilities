# Evidence, overrides and defaults

**Proposed default.** Give a practical answer immediately. Infer low-cost presentation features from positive evidence on human-facing outputs. Decline speculative side effects, irreversible state changes and queries without an input owner. Preserve uncertainty in the explanation even when the application needs a definite action.

This is a design recommendation drawn from [the callers](01-current-practice.md), [local comparisons](02-experiments.md) and [operation-specific failures](05-operations.md). No survey establishes one universal risk tolerance. Do not encode a terminal-wide optimistic or pessimistic setting as the only way to customise it.

## Four questions with different answers

1. **Implementation.** Does this responder support this operation or encoding, with what parameters? A mode query can establish recognition without establishing useful end-to-end behaviour.
2. **Reachability.** Which layer handles it? Can the request reach the intended destination and, if needed, can the reply return? Include transformations and partial results.
3. **Intent and permission.** What format is the user requesting? Does the host permit this operation now? A caller can supply a preference or a scoped correction. An application cannot authorise a terminal on the user's behalf.
4. **Recommendation.** Given the available routes, evidence, consequences of failure and user intent, use one candidate or fall back with a reason. An explicit request to encode colour into a file can succeed even though there is no terminal on that file.

For each finding distinguish supported, unsupported, unknown and conflicting evidence. Store current state or value separately. A refused action is not evidence of absent support. Scope negative facts narrowly. A present but reset 2004 mode, a rejected clipboard read, a blocked outward sequence and a silent client all lead to different next steps.

## What the conventions mean in practice

[The installed caller comparison](../research/foundations/policy/study.md) illustrates why a preference needs its original value and source. fzf 0.75.0 used colour with an empty `NO_COLOR` and kept only non-colour styles with `0`. In [the earlier npm study](../research/findings.md#f20), `0` left colour on the diagnostic PTY. A compatibility policy must identify the caller and destination it models.

| Source | Behaviour worth preserving or accounting for |
| --- | --- |
| [NO_COLOR](https://no-color.org/) | A nonempty value opts out of default colour, including the string `0`. Explicit user choices can override it. Its scope is colour. |
| [FORCE_COLOR](https://force-color.org/) | A nonempty value requests colour even through redirection. Programs add incompatible boolean and depth interpretations. |
| [CLICOLOR conventions](https://bixense.com/clicolors/) | Distinguish an ordinary TTY preference from forced colour. The proposal gives NO_COLOR priority. Treatment of empty and false-like strings varies. |
| [Node](https://github.com/nodejs/node/blob/main/lib/internal/tty.js) | Checks FORCE_COLOR first. Empty, `true` and `1` select basic colour, `2` indexed and `3` RGB. Other present values in the inspected switch yield one bit. Nonempty NO_COLOR applies later. |
| [supports-color](https://github.com/chalk/supports-color/blob/main/index.js) | Parses argv and environment. In 11.0.0, empty or true permits automatic depth with a minimum while numeric levels request an exact level, capped at 3. The zero case can short-circuit colour. [Measured differences](02-experiments.md) include NO_COLOR. |
| [Go colorprofile](https://github.com/charmbracelet/colorprofile/blob/main/env.go) | Parses NO_COLOR, CLICOLOR and CLICOLOR_FORCE with Go boolean parsing. The no-colour early return is conditional on a TTY. Thus `NO_COLOR=0` and arbitrary nonempty text differ from the informal standard. |
| [Rich](https://github.com/Textualize/rich/blob/main/rich/console.py) | In the ordinary terminal check a present FORCE_COLOR is tested for nonemptiness. NO_COLOR is also read separately. [pip](https://github.com/pypa/pip/blob/main/src/pip/_internal/utils/logging.py) explicitly handles interactivity in CI. |
| [supports-hyperlinks](https://github.com/chalk/supports-hyperlinks/blob/main/index.js) | Its usual path gates links on colour, with independent FORCE_HYPERLINK, flag and host exceptions. That coupling is a compatibility consideration. It does not demonstrate a protocol dependency. |

## A deterministic starting policy

**First constrain the destination.** The host declares machine data, human output, or a known replay target such as an ANSI-aware pager. For machine data skip decoration and probes even under force variables. Callers deliberately serialising escapes can choose a human/replay contract for that output. A file or pipe without such a declaration gets plain output by default. A known output-only channel cannot be used to acquire replies.

**Check the recipient.** In [the npm cases](../research/findings.md#f20), two pipes with identical TTY properties gave different results when merged. A human message sharing a sink reserved for machine output needs rerouting or structured encoding by the caller. A readable fallback can still corrupt that stream. A logger that escapes OSC 8 can safely receive a plain label and URL on a human channel.

**Then resolve explicit intent.** The application parses its own flags and configuration. It supplies the winning option and source. Recommended integration order is explicit per-call choice, command-line choice, tool configuration, environment conventions, then automatic detection. An explicit `auto` opts back into detection at that point. No argv inspection or environment mutation by the package. Report suppressed conflicting inputs in diagnostics.

For the default environment interpretation, apply the following in order to **colour alone**. Match exact tokens. Absent, empty and malformed inputs are distinct evidence.

| First applicable input | Proposed effect |
| --- | --- |
| Nonempty `NO_COLOR` | Omit colour, even for `0` or nonempty `false`. Empty defers. |
| `FORCE_COLOR=0` or `false` | Omit colour. |
| `FORCE_COLOR=1`, `2` or `3` | Request basic, indexed or RGB encoding respectively, even on a redirected human stream. Keep the inferred hardware depth separate. |
| `FORCE_COLOR=true` or present empty | Request at least basic, retaining better detected depth. This chooses the npm-style convention for the empty case. |
| Other FORCE_COLOR values | Report an unrecognised value and continue. No partial numeric parses. |
| Nonempty `CLICOLOR_FORCE` other than `0` or `false` | Force at least basic. Zero, false or empty removes the force. |
| `CLICOLOR=0` or `false` | Omit automatic colour. Positive values permit colour on a capable TTY and do not force it through a pipe. |
| No applicable preference | Infer from the target and evidence. A human TTY with a plausible colour profile can use it. Unknown, dumb or non-display targets fall back to plain text. |

This intentionally resolves conflicts differently from some implementations. Preserve an extension point for a caller-supplied preference resolver that can reproduce legacy semantics. Model link, motion and Unicode preferences independently. A CLI supporting `--hyperlink=always` or `FORCE_HYPERLINK` can translate that to link intent. A raw output option can suppress all decoration. Disabling colour on its own must not imply those requests.

This proposal diverges from [npm 11.21.3 on the measured PTY](../research/findings.md#f20) for both zero-valued variables. Each still produced styled diagnostics there. A host preserving its own convention can supply the resolved intent and its source.

## Weigh evidence by the claim it supports

* **Match scope first.** Filter by target, generation, responder, operation, encoding, version conditions and settings. Fresh measurements on another client are irrelevant. Do not resolve a conflict by counting correlated environment variables as independent votes.
* **Use the most direct applicable observation.** An observed effect on the same path supports delivery. A matched reply supports the specific property asked. A current mode report supersedes a startup assumption for that mode. A source-backed version rule can infer implementation. Terminfo and the environment can identify candidates. None of those alone proves delivery.
* **Respect explicit corrections.** A caller can declare that a layer is present, correct a measured fact or choose an encoding. Show the correction and the evidence it replaces. Preserve a known denial, blocked route or missing return channel. A preference never upgrades evidence strength.
* **Keep contradictions visible.** If comparable evidence disagrees, return a conflict and the competing reasons. Prefer a lower-risk candidate or abstain. A newer observation replaces an older sample of mutable state on the same subject. It does not erase unrelated facts.
* **Never promote silence to a permanent negative.** Distinguish deadline, malformed frame, unrecognised mode, missing database, unsupported operation and explicit denial. A scoped protocol negative can rule out the tested variant. A failed exchange may justify avoiding another immediate attempt on this session.

## Apply consequences to the candidate

| Failure if wrong | Default on thin evidence | Why |
| --- | --- | --- |
| Minor degradation, such as a reduced colour palette | Choose a lower positively indicated level. Accept ordinary TTY hints for basic style. | Fast paths in CLIs, fallback in htop and writer-side quantisation demonstrate useful graceful degradation. |
| Missing interaction, such as a label without a working link | Require a credible host or version hint and no unresolved intermediary for automatic OSC 8. Keep a visible URL fallback where the destination matters. | Rendering the label alone can lose the only usable address. |
| Misinterpretation, garbage or a wrong operation | Require evidence for that encoding on the relevant path or choose a simpler variant. | Screen's inverse video and the OSC 9 collision make “unsupported is ignored” an unsafe generalisation. |
| Lost input, irreversible state or a leaked reply | Require ownership, reachability, bounded execution and a tested restoration strategy where relevant. Skip by default if any is missing. | A query can affect the next prompt. A palette change without a matching pop can survive exit. |
| Clipboard, notifications, attention and host integration | Offer capability information without triggering anything. Require explicit invocation by the owner and a suitable route. Report unresolved host or OS permission. | A capability check must never read sensitive data, generate a notification or change the clipboard as a test. |

The fallback is an application action. A detector can explain why plain text is appropriate without manufacturing the text. [The API sketch](07-architecture.md) keeps the ordinary decision small and the evidence inspectable.
