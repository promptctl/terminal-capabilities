# Terminal capability research and preliminary design

**The project delivers questions, a repeatable process, tools that implement it and the evidence it produces.** A terminal maintainer can use those results to find a regression. A library author can turn the same findings into a recommendation. The process remains useful if the entire proposed API is replaced.

## Follow one investigation

| Deliverable | Start here | What you can do |
| --- | --- | --- |
| Questions | [Q01.1 and the question register](../research/questions.md) | Find the competing explanations and the observation that could separate them. |
| Process | [M01.1 and the research method](../research/README.md) | Repeat the comparison with an independently written instrument. |
| Implementation | [Recorder](../research/capture.py), [offline reader](../research/replay.py) and [counterexamples](../research/test_replay.py) | Collect another run or challenge the interpretation with no dependency on the library. |
| Evidence and results | [E01](../research/evidence/E01.json), [E02](../research/evidence/E02.json) and [finding F01](../research/findings.md) | Inspect exact bytes, compare both runs and see which conclusions remain out of reach. |

Run `python3 -I research/replay.py research/evidence/E01.json` from the checkout. The retained data show a configured pane answering a background query with no display attached. The same bytes can support a regression report today and a rule in a future detector.

## Three answers to the opening questions in [PROJECT.md](../PROJECT.md)

**Can a CLI print a link on stderr while stdout goes to a file?** Yes, if stderr has a suitable destination and the user wants links. In the [split-stream experiment](02-experiments.md), the detector accepted stderr and rejected stdout in the same process. Colour, animation and link detectors also disagreed under different environment settings. Check each operation against the actual writer. Keep machine output clean.

**Can an editor draw a curly underline through tmux?** In our captures, changing only the declared client features changed the result. With `hyperlinks,usstyle`, tmux re-emitted the underline and rewrote the link. With the default features and no upstream discovery replies, both disappeared. GNU Screen 4.00.03 turned the underline into plain underline plus inverse video. All four paths, including the direct control, preserved the text. A test that checked only the text would miss every difference.

**Who answers a background-colour query over SSH?** [SSH with a PTY](03-paths-and-versions.md) can carry the request to a local display or an intervening terminal. In a [local control experiment](02-experiments.md), a detached tmux pane gave no initial answer. Set its background to `#123456` and it returned that exact colour with no display attached. Scope the answer to the responder. The colour of an outer display can remain unknown even after a successful query.

## From evidence to design

[The current practice study](01-current-practice.md) follows the 17 consumers in the project brief plus fzf and k9s. Their workarounds supply research questions. The proposed library is one downstream response to those needs.

| Read | Use it to understand |
| --- | --- |
| [1. Current practice](01-current-practice.md) | Where applications rely on libraries, add rules, or correct mistakes |
| [2. Local experiments](02-experiments.md) | How to reproduce the detector disagreements, nested replies and output transformations |
| [3. Paths and versions](03-paths-and-versions.md) | What environment hints, platform APIs, terminfo, versions, settings and client paths establish |
| [4. Queries](04-queries.md) | Which replies prove what, who owns input and how to bound waiting |
| [5. Operations](05-operations.md) | Which features need independent encodings, permissions, restoration or fallbacks |
| [6. Policy](06-policy.md) | Where projects disagree and the proposed defaults for weak or conflicting evidence |
| [7. Architecture](07-architecture.md) | How a CLI and an interactive renderer can use the same evaluator |
| [8. Validation](08-validation.md) | Which results are measured, which come from sources and which need a real host |
| [9. Implementation backlog](09-backlog.md) | How to extend the studies and build consumers of their findings |

**Next research milestone.** Repeat the approach for [Q02.1](../research/questions.md). Can an independent reader distinguish the survival of a rewritten hyperlink from plain text, and what further evidence would establish that it can be clicked? Register the comparison before collecting the next set of captures.

**Library application.** A synchronous stderr link check can use those findings while preserving caller policy. An interactive renderer can request more evidence. Test whether two libraries can share an input owner without stealing keystrokes or leaking late replies.

Local measurements cover macOS PTYs, tmux, Screen and a headless terminal. Only the detached background study has a complete executable comparison and retained records so far. Windows, WSL, native Linux, browser, remote and GUI comparisons still need live checks. The API, preference order and time budgets are provisional.
