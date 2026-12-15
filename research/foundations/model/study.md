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
