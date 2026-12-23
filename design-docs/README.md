# Terminal capability research and preliminary design

**After 0.15.0** · The [D-series delivery map](12-next-stage.md#delivery-map) shows which detectors each epic ships, starting with diagnostic writers, OSC 8 links and colour depth. The [assessment](12-next-stage.md) traces those priorities to installed callers.

**The project delivers questions, a repeatable process, tools that implement it and the evidence it produces.** A terminal maintainer can use those results to find a regression. A library author can turn the same findings into a recommendation. The process remains useful if the entire proposed API is replaced.

Read the [findings](../research/findings.md) or run `python3 -I research/report.py` to compare the retained records offline. The [research guide](../research/README.md) explains how to repeat a measurement, test a contrary explanation or correct a finding.

Start with [six field comparisons](10-field-study.md) that follow npm, fzf, zsh, Crossterm and Ink through errors, rendering, input and cleanup. Then read [what the sixteen foundational studies changed](11-foundations.md) or open the [study index](../research/foundations/README.md) for methods, measurements, limits and offline replay.

## Follow one investigation

| Deliverable | Start here | What you can do |
| --- | --- | --- |
| Questions | [Q01.1 and the question register](../research/questions.md) | Find the competing explanations and the observation that could separate them. |
| Process | [M01.1 and the research method](../research/README.md) | Repeat the comparison with an independently written instrument. |
| Implementation | [Recorder](../research/capture.py), [offline reader](../research/replay.py) and [counterexamples](../research/test_replay.py) | Collect another run or challenge the interpretation with no dependency on the library. |
| Evidence and results | [E01](../research/evidence/E01.json), [E02](../research/evidence/E02.json) and [finding F01](../research/findings.md) | Inspect exact bytes, compare both runs and see which conclusions remain out of reach. |

Run `python3 -I research/replay.py research/evidence/E01.json` from the checkout. The retained data show a configured pane answering a background query with no display attached. The same bytes can support a regression report today and a rule in a future detector.

## Three answers to the opening questions in [PROJECT.md](../PROJECT.md)

**Can a CLI print a link on stderr while stdout goes to a file?** Yes, if stderr has a suitable destination and the user wants links. In the [split-stream experiment](../research/findings.md#f04), the detector accepted stderr and rejected stdout in the same process. Colour, animation and link detectors also disagreed under different environment settings. [Testing npm's actual formatter](../research/findings.md#f20) exposed an additional condition. The logger must preserve the link. A shared pipe can also mix diagnostics into the machine report even with all styling disabled.

**Can an editor draw a curly underline through tmux?** [Six controlled paths](../research/findings.md#f02) preserved all the text. On tmux 3.8a with no upstream replies, `usstyle` preserved the curly underline and `hyperlinks` preserved activation in the browser fixture. Either effect could survive without the other. Screen 4.00.03 turned the underline into single underline plus inverse video.

**Who answers a background-colour query over SSH?** [SSH with a PTY](03-paths-and-versions.md) can carry the request to a local display or an intervening terminal. In a [local control experiment](../research/findings.md#f01), a detached tmux pane gave no initial answer. Set its background to `#123456` and it returned that exact colour with no display attached. Scope the answer to the responder. The colour of an outer display can remain unknown even after a successful query.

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
| [10. Field comparisons](10-field-study.md) | Where application outcomes contradicted the earlier predictions |
| [11. Foundations](11-foundations.md) | What the sixteen comparisons change about the design and implementation checks |
| [12. Next stage](12-next-stage.md) | Which application workflows and terminal effects each D-series epic targets |
| [13. Implementation map](13-implementation-map.md) | Where to start each D8–D13 ticket, which typed stub to fill and which results to verify |

**What survives a handoff?** In [the reader study](../research/findings.md#f06), a delayed reply to a cancelled request looked identical to a fresh reply in the next reader’s byte stream. In [the shared pane](../research/findings.md#f08), two tmux clients received different styles at the same time. The pane read one client’s queued input after it detached. The surviving client answered the earlier query after a same-size replacement joined. A host needs to track both who can see the output and which earlier requests could still answer.

**Scope.** The [foundations index](../research/foundations/README.md) separates successful controls from failed launches and unobserved effects. It covers installed macOS applications, Ubuntu desktop packages on Xvfb, a Linux kernel console, Windows and WSL, browser widgets, JupyterLab, local SSH and nested multiplexers. Each claim applies to the recorded build and path. The API, preference order and time budgets remain provisional.
