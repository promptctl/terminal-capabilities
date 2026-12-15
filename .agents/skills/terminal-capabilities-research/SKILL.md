---
name: terminal-capabilities-research
description: "Use in terminal-capabilities to map questions and sources, investigate real callers and terminals, design or run controlled comparisons, replay evidence or challenge a finding. Produces reusable research independently of the detection API."
---

# Investigate terminal behaviour

**If the detection library disappeared tomorrow, what could someone still learn, run and dispute?** The [project](../../../PROJECT.md#what-the-project-delivers) publishes four things in their own right. Keep the questions, the method, the tools that implement it, and the evidence with its interpretation usable independently. A different team should be able to build a different API from the same work.

## Find the question before choosing the experiment

Start with what someone is trying to do, who receives the result and what goes wrong if we guess. Read the relevant [registered questions](../../../research/questions.md), [caller survey](../../../design-docs/01-current-practice.md) and prior findings. For ticket work, read `lit show <id>`, follow the repo's Lit workflow and keep the ticket current. Reuse a sound comparison. Repair a missing prerequisite before building on it.

- **If asked what to investigate**, stop at a prioritised map. For each need, name the competing explanations, the observation that would separate them and where to look. For a broad survey, include detection libraries across languages, their real callers, software that handles detection internally, protocols and terminal implementations. Rank by consequences, prevalence, disagreement and cost to distinguish. Leave unmeasured claims open.
- **If asked to investigate**, trace what callers actually do with the answer. Pin relevant sources and builds. Where parallel investigation is useful and authorised, divide independent questions or hosts, then inspect the underlying records yourself and reconcile disagreement.

“What does this layer change?”, “Which override wins in practice?” and “What do callers do on silence?” are empirical questions. Answer them with evidence instead of asking the owner to decide. The [different responses to `NO_COLOR=0`](../../../research/foundations/policy/study.md) describe two callers. Which fallback to recommend is a separate policy judgement.

## Register before collecting

Use the [research procedure and revision rules](../../../research/README.md#from-a-question-to-a-finding). Follow a nearby [comparison](../../../research/comparisons.md) or [foundational study](../../../research/foundations/README.md).

1. Reuse or register a question (`Q`) with its scope, beneficiary and discriminating observation. Give a distinct phenomenon its own question. Record why the question matters now.
2. Record a versioned method (`M`) before the run. State the prediction and what would overturn it. Specify the operation, exact builds and settings, outgoing and return paths, control, change under test, independent observer, timing, invalidation criteria and restoration. Leave a reviewable revision of the method and instruments used.
3. Separate what the caller could know **before writing** from what the observer learns afterward. Try to produce the [same caller-visible facts with different outcomes](../../../research/foundations/model/study.md). Identify who could supply the missing fact and when. If nobody can distinguish the cases in time, that limit is a result.

## Follow the effect to the recipient

Keep the collector, fixtures and offline reader independent of the detector. Use controlled inputs and disposable endpoints. Follow the [record and isolation guidance](../../../design-docs/08-validation.md#a-record-someone-else-can-reproduce). Verify the effective setting after changing it. Choose an observer capable of seeing the claimed effect. A parser can show a stored URI. Activation needs a handler and an observed destination.

Challenge lab predictions in installed applications and real terminals. Keep native Linux, Windows and WSL distinct. VS Code and xterm.js are useful when the claim concerns their actual host or widget. Leave Codespaces and Google Cloud Shell archived unless the user reprioritises them. For rich-js, use the existing high-level capability inventory. Defer the source inspection suggested in the original project brief until the integration trial.

“The picker returned the right row” misses what happened at the next prompt. In [F21 and F25](../../../design-docs/10-field-study.md), fzf changed the next paste and zsh could repair the mode on return. Observe the raw handoff **and the line the editor accepts**. Likewise, follow a diagnostic through its logger into the final pipe, or a delayed answer past cancellation into the next reader. Observe cleanup before resetting the fixture.

## Keep the result open to challenge

- Give each run a fresh evidence ID (`E`). Retain controlled inputs, ordered observations, clocks, provenance, tool digests, configuration, paths, exit and cleanup. Label induced delays, simulations and redactions. Distinguish explicit rejection, silence, failed setup and an unattempted check.
- Challenge the reader on copies. Change an outcome while preserving the controls. The interpretation should change. Break a control while preserving the apparent success. The reader should withdraw that comparison. Preserve failed pilots and contrary results. Correct an interpretation without rewriting the original run.
- Scope the finding (`F`) to what the evidence supports. Link the question, method, records, derivation, limits and any superseded claim. Update the appropriate [report](../../../research/report.py) or [catalogue](../../../research/foundations/catalogue.py) and its tests. From a clean export, run the affected reader, its counterexamples and `python3 -IB research/report.py`. For foundations use `python3 -IB research/foundations/catalogue.py <study> --tests`. Give the next investigator separate commands for replay and fresh collection.

**When reality contradicts the prediction, check the controls first.** If they held, keep the counterexample and revise the claim. If the instrument missed the effect, repair it. Revise the method when the stimulus, controls, window or interpretation criteria change. Give a fresh capture its own ID. Feed the gap back into the questions, design and Lit acceptance checks it affects.

A well-supported inconclusive result can finish research. Record what changed, what remains unknown and how to challenge it without the library. When the assignment also calls for library behaviour, take that evidence into [$terminal-capabilities-implementation](../terminal-capabilities-implementation/SKILL.md).
