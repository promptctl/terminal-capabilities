# What the caller actually needs

A user who pipes a dependency report into another command needs that command to parse it. A picker must leave the shell ready for the next paste. An interactive renderer needs its first frame to finish, a usable keyboard and a clean exit. **Every one of those tasks can fail while a narrower capability test passes.**

We tested installed applications and real library calls with synthetic data in isolated sessions. The [six findings](../research/findings.md#f20) include the measurements. Run `python3 -I research/report.py` from the repository root to inspect the evidence without launching a terminal. These comparisons identify failure mechanisms. They do not estimate how often users experience them.

## Where the earlier predictions broke

| Starting evidence | What the caller would risk assuming | What reached the recipient |
| --- | --- | --- |
| [F04](../research/findings.md#f04) distinguishes stdout from stderr | Plain output protects machine consumers | [npm](../research/findings.md#f20) emitted valid JSON and useful diagnostics separately. Combining them broke parsing with zero colour escapes. The clean project alone hid the failure. |
| [F02](../research/findings.md#f02) follows an encoded link through the terminal path | A usable terminal link will survive the logger | [npm's Display](../research/findings.md#f20) escaped the control characters before the terminal could interpret them. A readable URL survived. |
| [F05](../research/findings.md#f05) distinguishes mode reports from silence | If the result is right, the picker restored the session | [fzf](../research/findings.md#f21) selected the right row even when withholding just one reply changed the next paste. Cancelling exposed the same loss. |
| [F21](../research/findings.md#f21) sees plain bytes at the next reader | The next shell edit will be broken | [zsh](../research/findings.md#f25) enabled bracketed paste on entry. Its editor accepted the literal text in all four normal starts. Only suppressing that enable on a previously plain path changed the accepted line. |
| [F06](../research/findings.md#f06) saw a parser answer inside an update | An input owner and a deadline suffice for startup | [Crossterm in WezTerm](../research/findings.md#f22) returned support in about 4 ms before opening. Inside the frame it returned an error after about 2 seconds. The next reader received two replies. |
| [F22](../research/findings.md#f22) suggests asking before the frame | Moving the call earlier fixes startup | [Ink](../research/findings.md#f23) already asked early. The hook saw only the right key, yet piped stderr received a cursor command. With [terminal echo enabled](../research/findings.md#f24), a printable copy of the reply reached the display path. |

## The smallest useful integrations

### A CLI author can keep a simple direct write

Keep a single synchronous check for a human writing directly to one stream. A program with machine output also knows the format, how it arranged its writers and whether a logger rewrites controls. Let it declare just those facts. The same terminal might be suitable for a direct link, plain text through a logger and no diagnostic at all on a pipe reserved for data.

Evaluate in the order the bytes travel. First check that the message belongs at that destination. Next check what the formatter preserves for this operation. Then evaluate downstream terminal layers. Preserve the reason for rejection at each step. Disabling styling cannot repair a stream containing two message formats.

A known shared machine sink needs a routing warning even if the text is plain. The host can move diagnostics to a distinct channel or use its structured error format. Unknown overlap stays unknown. No environment key tells us what a shell or downstream collector will merge. A library must not promise to keep a stream parseable unless the caller controls the route through the recipient.

**Proof of fit.** Give an adopter the npm fixture, a broken dependency and the same stream roles. Can it choose a readable fallback before handing the text to the logger, surface the shared-sink hazard, and preserve the diagnosis without its own terminal-name table? Parse the complete received document. Test the failing invocation as well as the successful one.

### A picker needs three endpoints and a return path

A piped list, a result pipe and a controlling terminal can coexist. Let the caller identify the interactive pair independently of the data streams. The terminal input owner already has to recognise paste boundaries. Share observations through that owner so it can make one decision about whether to borrow an existing mode.

Knowing how to enable bracketed paste does not tell us how it was set at entry. Store the observed state, its owner and what the application actually changed. Return unknown when a report goes missing. Where the application cannot afford to alter the next interaction, leave a mode alone unless the owner can restore it. The host applies changes and performs cleanup while it still owns the connection.

**Proof of fit.** Check query, selected record, exit and cancellation. Let the terminal process the final writes and inspect what a real successor receives without flushing. Keep terminal-emulator modes, kernel settings and application behaviour as separate observations. Then inspect the line accepted by an actual editor. In [the ZLE trial](../research/findings.md#f25) the editor repaired the lost framing, and its own reset changed what a still later reader would inherit.

### A renderer needs a safe time to ask

The useful interval lies **after** the host has prepared the input path and **outside** an update whose release depends on the answer. Querying as early as possible can expose an echoed reply. Querying later inside a blocking render can strand the reply until the caller stops waiting. Extending the timeout makes that cycle more expensive.

1. Render from a passive snapshot immediately. Keep the first frame independent of probe completion.
2. Let the existing owner supply observations or offer an exchange when it can receive the reply safely. On a PTY this includes the line discipline. A host that already dispatches parsed events can supply those directly.
3. Register interest before sending. At the actual write, let the host check the current owner, echo exposure, frame and paste state. If blocked, leave the request unsent and explain why. The host can offer a later opportunity.
4. After a write, keep the distinction between completion for the caller and possible replies still on the connection. Carry unresolved reply shapes through handoff. The [same-size replacement study](../research/findings.md#f08) shows why refreshing display identity alone is insufficient.
5. Check what the framework requested, what state the host applied, what the application received, and where cleanup went. Only the host can coordinate its other libraries and their exit handlers.

**Proof of fit.** Reuse the framework's input loop. Compare disabled, prompt and delayed delivery with the same application. A new implementation must demonstrate that it can decline an unsafe exchange, complete a frame, hand off ordinary keys and preserve every output sink through exit. An in-process timer cannot rescue an independently blocking library call.

## How a discrepancy changes the next experiment

The first native study made us change callers. We asked whether an event-loop framework showed the same failure, keeping the WezTerm build fixed. It exposed two blind spots in our own instrumentation.

* The first Ink recorder rejected nonempty stderr. We retained [that failure](../research/failed/P23a.json), revised [the procedure](../research/comparisons.md#q231--m232) and measured the actual cleanup command. Checking streams only until the last application message would have missed it.
* The corrected recorder had a successful public hook and a clean flag transition. Reading the opposite direction exposed printable text. We registered [a separate question](../research/questions.md#q241), changed one PTY flag and recovered both the presence and absence of that text. This is why the [process](../research/README.md#checking-a-prediction-against-an-application) now asks for a recipient beyond the first apparent success.

The path through the application, the initial terminal state and the timing of the write belong in the comparison. A table indexed by emulator and version alone would give the same advice to the two Crossterm calls and to both echo conditions.

## What later studies established

The [evidence model](../research/foundations/model/study.md) reused all six observations. It separates facts available before a write from outcomes only the recipient could observe afterward.

| Field question | Later check and remaining limit |
| --- | --- |
| Can the host describe the route without duplicating detection? | The [installed writer](../research/implementation/A4.md) and [colour policy](../research/implementation/A5.md) check delivery, intent and the split npm streams. A [CLI adoption trial](09-backlog.md#acceptance-checks-from-the-field-study) still needs to count special cases in a real integration and parse the final merged report. |
| Does a complete widget recover as the fresh editor did? | In the [shared ZLE widget](../research/foundations/widget/study.md), the resumed editor accepted a different line when the mode reply was withheld after selection, cancellation and interruption. The [picker comparison](../research/findings.md#f47) observes state before the editor can change it. A withheld reply is an intervention. |
| Can a renderer send safely during startup and handoff? | [F36](../research/foundations/input/study.md#f36) checks stale replies in an interactive caller. [F45](../research/findings.md#f45) tests replies after restoring echo. [F48](../research/findings.md#f48) follows a delayed response into the successor. Keep first visible paint, physical keys and the dispatch log separate when comparing hosts. These trials cannot establish a general timeout. |

The six original studies used macOS arm64, private PTYs and controlled input. fzf used a real xterm.js engine in headless Chrome. A zsh editor inherited replayed display history on a fresh PTY. The native trials used actual WezTerm GUI processes with explicit keyboard support, a minimal Rust caller and a minimal React app. We have no user telemetry or usability interviews. The [architecture examples](07-architecture.md) now show the 0.x contract. The six original comparisons ran independently of this package.
