# When the same observation predicts two outcomes

## Q26.1

Can a renderer decide what will reach the recipient from the facts available **before** acting? A capability model fails if it has to smuggle a later outcome into its inputs. A second failure is claiming to recognise a case where the caller could not have told the two histories apart.

## M26.1

This is a secondary analysis of existing observations. The differences are already known. Register the projections before extracting examples. Use the original records and checks from [the field revision](https://github.com/promptctl/terminal-capabilities/tree/0620b05dee5efc16f881b160009d8c42885ffd58/research), including the stronger E14 client control. Record input digests and source locations. Reject missing, unpaired or failed controls. A changed outcome under valid controls is a result.

For each pair hold a plausible coarse description fixed. Ask whether the recipient observations differ, then name the smallest additional fact that distinguishes the paths and who can know it. Evaluate that fact against the [proposed architecture](https://github.com/promptctl/terminal-capabilities/blob/0620b05dee5efc16f881b160009d8c42885ffd58/design-docs/07-architecture.md). Check whether the extra fact was available to an application before dispatch, only to a cooperating host, or only to the experimental controller. Where it is unavailable, retain both possible outcomes.

| Source | Hold fixed | Vary or withhold | Independent check |
| --- | --- | --- | --- |
| E15 | CLI arguments, fixture and pipe types | Alias the sinks | Parse the complete recipient stream |
| E15 | Supplied label and URL, stderr PTY | Direct writer or formatter | Compare exact link framing |
| E14 | One pane, instant of redraw, size and TERM | Per-client features | Compare target bytes on both clients in the same marked frame |
| E17 | Native build and library call | Frame schedule | Compare return and subsequent input |
| E18–E19 | App, host, delivered answer and ordinary key | PTY echo | Check output before the frame and the public event |
| E16 and E20 | Same fzf history and reported mode loss | Relay the returning editor's enable or withhold it | Compare the accepted line, separate from the inherited bytes |
| E11 | Successor's query and input | Controller releases a response to the old or current request | Compare complete input including the paste. Exclude controller-only tags from observable evidence |

Check the proposed model against at least one non-POSIX path as the other studies arrive. A terminal's build or an emitted sequence alone cannot establish activation, paint or physical key handling. Keep these recipient boundaries explicit.

## F26

Run `python3 -I research/foundations/model/read.py research/foundations/model/E21.json` from the repository root. [E21](E21.json) retains the paired inputs. To challenge the extraction itself, fetch the field revision above and run `python3 -I research/foundations/model/collect.py > new.json`. Compare `sources` and `slices`, which identify the original files and preserve the observations used here. The new extraction time will differ. The collector runs the field revision’s offline checks before extracting records. The independent reader runs without Git or those files.

The reader projects each record twice. With each row’s fixed inputs, both outcomes are possible. “Separates” means the added observation differed across this pair. It does not establish a sufficient condition in other runs. Timings distinguish these individual trials by chance. A clock cannot label an untagged response.

| Pair and recipient | Outcomes under the coarse description | Who could distinguish the cases, and when | Consequence for the proposed model |
| --- | --- | --- | --- |
| E15 report parser | The same 459 bytes parsed alone. With 158 diagnostic bytes interleaved the complete document failed. | The launcher knows the redirections before spawn. Two non-TTY descriptors alone omit this fact. | Keep sink overlap separate from per-output hints. A text fallback still corrupts the document. |
| E15 diagnostic | The direct link kept its framing. The logger printed the escapes. | The writer knows its formatter. The effect requires a declaration or prior measurement specific to that operation. | Keep the formatter step before the first terminal hop. |
| E14 simultaneous clients | Only A received the framed target in SHOWTWO. Both received the label. | The server knew the attached clients and their different feature sets. The pane alone could not choose one. | Evaluate per client at that instant. Several features differed, so this pair alone cannot isolate the cause or prove a click. |
| E17 first and second WezTerm builds, each compared with itself | Before the frame the call succeeded. Inside it the call failed and keyboard status bytes were available later. | The renderer knew whether it had opened the frame at dispatch. The later read cannot predict the original response time. | Keep dispatch conditions with the attempt. A call error cannot demote support for that build. |
| E18 app and host identity, E19 PTY output | The key hook saw x in both runs. Only the echoing PTY returned printable `^[[?0u` before the frame. | The PTY owner could inspect echo. The state still has to hold when the answer arrives. | Track exposure over the reply interval. A clean hook leaves other sinks untested. |
| E16 raw reader and E20 reconstructed edit | The raw reader saw plain `next` in the withheld case. Starting there, the editor accepted A, Ctrl-A, B when its enable reached the endpoint and BA when it didn't. | Only the relay verified delivery. The previous owner could not know the next owner’s repair. | End a claim about inherited mode at the next mutation. Compare the real widget separately. |
| E11 successor | An old answer and a current one produced the same complete input, including the paste. | Only the controller knew which request it released. The reader’s acquisition order and input still leave both explanations possible. | Preserve unattributed input. A correlated reply or proof of a clean independent channel could distinguish these histories. A fresh local request number cannot. |

The [architecture](https://github.com/promptctl/terminal-capabilities/blob/0620b05dee5efc16f881b160009d8c42885ffd58/design-docs/07-architecture.md) already has subjects, generations, delivery and dispatch checks. These pairs supply tests for those distinctions. Two additions matter for A2 and B1. Name the observer who can supply each fact, and say **when** the fact applies relative to the action. A record can explain a failure using facts that a live recommendation cannot have. A missing declaration leaves the alternatives open. Restrict the finding to these routes and versions. This secondary analysis adds no independent live trials.

### External check on the model

Run `python3 -I research/foundations/model/read.py research/foundations/model/E21.json research/foundations/browser/E26.json research/foundations/clipboard/E32.json` for both projections. The reader runs the primary controls first. Both examples are local operations inside a browser, with no PTY in the decision.

* [E26](../browser/study.md#f31) held the xterm.js build, bytes, position, geometry and current declining handler fixed. After replacement on the same row the previous callback still accepted the link. Visiting another row between replacements produced a decline. A writer could see neither the pointer history nor the stale callback. A host could record the earlier movement. Only dispatch identified the callback actually invoked.
* [E32](../clipboard/study.md#f37) held the engine, add-on and write operation fixed. Changing the independent write grant changed the synthetic selection. Even **after** the operation both writers had only the same cursor reply. A cooperating provider could supply its policy before the action and attest to its effect afterward.

A2 and B1 therefore need participants such as an embedding application and provider without inventing a process, descriptor or controlling terminal. Record both the interval over which a declaration applies and the operation that consumes it. A declaration that a new handler exists cannot certify that a previously resolved cell uses it. The process side can preserve the unresolved alternatives. [F36](../input/study.md#f36) supplies a further application consequence of E11. A stale frame changed negotiation before the real reply became available.
