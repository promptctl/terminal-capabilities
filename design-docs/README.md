# Terminal capability research and preliminary design

**Evaluate one operation on one output path.** Give the caller an immediate recommendation, the evidence behind it and a way to refine it. [The investigation](01-current-practice.md) follows the 17 consumers in the project brief plus fzf and k9s, from a command printing a link to a full-screen editor negotiating input.

## Three answers to the opening questions in [PROJECT.md](../PROJECT.md)

**Can a CLI print a link on stderr while stdout goes to a file?** Yes, if stderr has a suitable destination and the user wants links. In the [split-stream experiment](02-experiments.md), the detector accepted stderr and rejected stdout in the same process. Colour, animation and link detectors also disagreed under different environment settings. Check each operation against the actual writer. Keep machine output clean.

**Can an editor draw a curly underline through tmux?** In our captures, changing only the declared client features changed the result. With `hyperlinks,usstyle`, tmux re-emitted the underline and rewrote the link. With the default features and no upstream discovery replies, both disappeared. GNU Screen 4.00.03 turned the underline into plain underline plus inverse video. All four paths, including the direct control, preserved the text. A test that checked only the text would miss every difference.

**Who answers a background-colour query over SSH?** [SSH with a PTY](03-paths-and-versions.md) can carry the request to a local display or an intervening terminal. In a [local control experiment](02-experiments.md), a detached tmux pane gave no initial answer. Set its background to `#123456` and it returned that exact colour with no display attached. Scope the answer to the responder. The colour of an outer display can remain unknown even after a successful query.

## From evidence to design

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
| [9. Implementation backlog](09-backlog.md) | How to build and test the design in 21 work items with dependencies and acceptance criteria |

Start with a synchronous, browser-safe check for the stderr link. Keep support, current state, reachability, permission and preference separate so the explanation survives a change of policy. A renderer can supply more observations and request bounded probes through its existing input loop. Each reply produces a new snapshot. The application retains control of rendering.

**The first assumption to test** is whether two libraries can share that loop without stealing keystrokes or leaking late replies. Try both a host that already parses replies and one that supplies raw bytes. Keep the synchronous path useful when either host cannot safely probe.

This is a preliminary design. The local measurements cover macOS PTYs, tmux, Screen and a headless terminal. The Windows, WSL, native Linux, browser, remote and GUI comparisons include source findings and a plan for live checks. The proposed API, preference order and time budgets remain subject to those tests.
