# What the evidence changes about the design

A renderer can get the right key event, finish a successful negotiation and still leave a reply for the next program. [Eight fresh Ink sessions](../research/foundations/input/study.md#f36) exposed that combination. The strongest test held the genuine answer until after the application exited. Adding an earlier matching answer changed the terminal’s keyboard encoding. The application reported the same keys. The next reader received the genuine answer alongside its own input.

This is the central design constraint. **What the caller could establish before acting, what happened at a particular boundary and what the recipient experienced are three different questions.** Preserve enough evidence to answer each independently. The [study index](../research/foundations/README.md) links the measurements, including where the controls failed. The rules below are design proposals derived from those comparisons.

## How much can the caller know?

Consider a command writing a link to stderr and a document to stdout. Work through it in the order the caller has to act.

1. **Identify the recipient and the writer.** If a launcher directs both streams into one machine-readable document, even a plain diagnostic can invalidate it. A logger can quote a sequence that the terminal would otherwise accept. A process with no TTY can still feed a fully functioning widget. Ask the caller what owns the sink, whether the destinations overlap and what transformations apply. Preserve missing information. [F26](../research/foundations/model/study.md#f26) and [F32](../research/foundations/transport/study.md#f32)
2. **Follow the operation through the known path.** Screen retained the visible label and lost the target in either nesting order with tmux. tmux alone preserved the target before and after a split. A pane may answer a query locally while forwarding a different request to a client. Track processing and forwarding for this operation in each direction. An unknown hop leaves an interval within which the loss could have occurred. [F32](../research/foundations/transport/study.md#f32) and [F40](../research/foundations/images/study.md#f40)
3. **Name the actual effect.** For a link, distinguish authorising an escape, associating the target with the right cells and invoking the intended handler for a gesture. One native renderer also activated the opening bracket. A browser invoked a previous handler over a replaced row. A VTE setting changed whether an otherwise identical engine returned a target under the pointer. A link whose destination must survive needs a readable fallback if the available observations fall short. [F27](../research/foundations/macos/study.md#f27), [F28](../research/foundations/linux/study.md) and [F31](../research/foundations/browser/study.md#f31)
4. **Apply the caller’s policy.** Preserve the reported evidence even when policy determines a different action. Explain which signal won, where it came from and why that tradeoff fits this destination. A host declaration can establish intent or registration. Only an observed dispatch can identify the callback that handled that click. [F34](../research/foundations/policy/study.md)

A simple CLI should be able to supply a destination, known preferences and the facts already in hand. It need not construct a complete path, acquire input or run a probe. A host that knows its panes, clients, handlers and owners can supply those extra observations. Both consumers should get the same interpretation when they supply the same information. An advanced host must also be able to ask which fact is missing and which participant could provide it.

## What an observation has to preserve

| Information | Why it changes an answer | Implementation check |
| --- | --- | --- |
| Subject, observer and recipient | A shell, pane and display can all consume parts of one operation. A provider may have no stream at all. | A2 and B1 should represent the provider in [F37](../research/foundations/clipboard/study.md#f37) and the separate consumers in [F39](../research/foundations/shell/study.md#f39). |
| Operation, parameters and effect | An image by file depends on visibility at the resolver. A default background can be the opposite of the visible cell. | C4 and C5 should preserve the access method, style context, measured span and lifetime in [F40](../research/foundations/images/study.md#f40) and [F41](../research/foundations/colour/study.md#f41). |
| Evidence kind and scope | A source tag, installed option, effective setting, emitted bytes and actual UI action establish different facts. | A3 should account for tmux 3.2a forwarding a wrapped link without recognising the option. For native links, 3.3a accepted a requested feature without listing it on the client. Version 3.4 listed it and rewrote the link ID. [F33](../research/foundations/builds/study.md) |
| Time relative to the decision | A caller cannot use a future observation in its original decision. Replacing a handler may leave an earlier cell binding live. | A2 and A6 should explain the initial recommendation from its original snapshot, then the revised one after a new observation. [F26](../research/foundations/model/study.md#external-check-on-the-model) |
| Path and current ownership | Dimensions can belong to the pane, outer client or backend. Echo, pending bytes and mode changes can outlive the caller. | B2, B4–5 and C3 should compare a split without a window resize, a widget resize without a backend resize and a handoff with delayed input. [F31](../research/foundations/browser/study.md#f31), [F32](../research/foundations/transport/study.md#f32) and [F36](../research/foundations/input/study.md#f36) |
| Provenance and limits | Silence, a failed measurement, a denial and a successful empty result can look alike at one boundary. | The reader must preserve competing explanations when observations coincide. A known failed control supplies no product-level negative. [F37](../research/foundations/clipboard/study.md#f37) |

These are information requirements. They need not be fields every caller fills out. The [architecture](07-architecture.md) can keep immutable observations, separately sourced rules and a pure evaluator. Adapters supply facts from the environment, host APIs or a cooperating input loop. Derived claims refer back to their inputs so corrections can invalidate exactly the affected recommendations.

## Which Windows endpoint answered?

On [Windows Server 2025](../research/foundations/windows/study.md), the new console exposed mode flags on all three standard handles. The redirected pipe exposed none. In our controlled ConPTY launch, the three standard handles also failed `GetConsoleMode` with error 6, yet separately opened `CONIN$` and `CONOUT$` exposed modes 503 and 7. Those handles described the console. They could not establish what happened to a write on some other handle.

The native and [WSL 2](../research/foundations/wsl/study.md) children both saw the controlled host change from 80 × 24 to 100 × 32 and received the synthetic key. The native process got a cursor reply. The WSL process received no query replies in the observation window. Only its input descriptor reported a TTY. The working key and resize cannot establish a working query path. The WSL case also changed the launcher and endpoint topology, so this result cannot be attributed to WSL alone.

The [desktop pairs](../research/foundations/wsl/paired.md) give a different comparison. Native and WSL replies agreed for all six shared requests within Windows Terminal and within ConEmu. Both answered the cursor request. Only Windows Terminal answered the two default-colour requests. A Windows adapter should record the handle that was examined, the device actually used, the frontend, and where a response was observed. A WSL adapter can retain Linux descriptor evidence and independently supplied Windows host facts without copying one host’s reply behaviour onto every WSL process.

## Ownership during a query

Before submission, identify the input owner, matching frames already buffered, echo exposure, synchronization state and the return path. Recheck changeable facts at the actual write. A queued intent has yet to send anything. After a possible write, local cancellation can settle a subscriber while an answer remains in flight.

* [F36](../research/foundations/input/study.md#f36) shows why the host must account for **both** an earlier matching frame and future traffic. A local request number cannot identify which query caused untagged input. Where attribution is impossible, keep that uncertainty visible to the input owner.
* [F40](../research/foundations/images/study.md#f40) shows why an ordered write queue cannot supply response identity. Match the full grammar including available selectors and identifiers. A cursor reply arrived before a previously requested image acknowledgement.
* [F35](../research/foundations/widget/study.md) follows the resumed editor through an actual accepted edit. Cursor visibility and a normal screen were restored even where paste handling changed the accepted line. Scope restoration claims to the state checked and the owner that next mutates it.
* [F39](../research/foundations/shell/study.md#f39) demonstrates why even identical mark payloads can mean different things. Record where they occur relative to prompt construction, then check status and navigation independently.

An advanced renderer can use its own input dispatcher and opt into bounded queries. Where ownership or exposure cannot be established, retain passive observations and explain why a query was skipped. Avoid taking over a live stream or discarding unclassified input. The measured local intervals include scheduling and deliberate holds. They supply test cases for timing instrumentation, not a universal timeout.

## What to do when the evidence is thin

Choose by consequence and by the operation the person needs. The [caller comparison](../research/foundations/policy/study.md) shows why a detector’s convention is only part of the answer. With `NO_COLOR=0`, fzf omitted colour parameters while npm still coloured its diagnostic PTY. The ripgrep pipe was already plain in automatic mode. An explicit flag put colour bytes into that same pipe. Preserve the value, source, destination and requested operation so the caller can explain a different choice.

The [Linux console](../research/foundations/linux/study.md) stored different attributes on the two test letters without answering either default-colour query. The released [Alacritty grids](../research/foundations/builds/study.md) differed on whether the same label stored a URI. These observations constrain separate questions about stored attributes, available samples and activation.

| Caller need | Proposed response to uncertainty | Observation that could improve it |
| --- | --- | --- |
| Optional colour in a human message | Allow a harmless style choice under the caller’s preference. Preserve a plain representation. | A declaration for this output, its role and the active style. |
| Reach a link or identify a missing image | Preserve the destination or a textual description independently of decoration. | A working handler and target scope, or evidence of access and visible placement for that medium. |
| Preserve a machine-readable document | Keep diagnostics out of the data sink, including plain diagnostics. | A declaration of separate sinks or an explicit serialization contract. |
| Show progress without interrupting the user | Use ordinary status text if the host could interpret the update as a notification. | The active handler for that subcommand and its interaction with other registrations. [F38](../research/foundations/progress/study.md#f38) |
| Change a shared mode, access a clipboard or acquire input | Require a cooperating owner with the relevant authority and a usable cleanup or handoff path. | A per-operation grant, a scoped initial state and an owner that can observe what follows. |

## What to build first

Start with a browser-safe way to describe one writer, its destination, supplied facts and an explanation that can be replayed against these records. Exercise it on links, colour and layout across a pipe, a pane and an embedded widget. Then add route composition and optional live queries under a host-owned dispatcher. Keep the effect generators and window automation in the research tools. Replacing the API should leave every comparison runnable.

The [Lit acceptance checks](09-backlog.md) carry the measured cases into the relevant work. This sequence is a design recommendation. The [project release policy](../PROJECT.md#releases) remains independent of any feature threshold. The evidence supports starting an implementation. It does not establish universal terminal coverage or a stable API.
