---
name: terminal-capabilities-implementation
description: "Use in terminal-capabilities to implement or change the detection library, work an implementation ticket, test an installed consumer or verify a 0.x release. Connects caller behaviour to independent research and sends unsupported assumptions back for investigation."
---

# Implement terminal capability detection

**What can the caller safely do now, and can they tell why?** A short command needs a useful answer before its first write. A renderer needs to refine that answer while keeping its input loop, encoders and first frame. Serve both from the same evidence. The API is replaceable. The observations and the ability to challenge them must survive a redesign.

## Start with the caller and the evidence

For ticket work, start with the requested ticket or `lit next` when asked to pull work. Read `lit show <id>`, its prerequisites and the [acceptance checks](../../../design-docs/09-backlog.md#completion-standard-for-every-behaviour-change). Follow the checkout's Lit plan and review workflow. Keep phases, evidence pointers and remaining work accurate as the work proceeds.

1. Name the caller, operation, recipient, failure cost and current versus intended outcome. Inspect the [shipped API](../../../README.md), existing tests and [implementation studies](../../../research/README.md#check-the-library-against-the-studies). Reuse what works. A parser accepting a response can still leave the caller unable to tell which surface answered.
2. Trace each changed claim to a scoped finding and its underlying records. Replay the relevant controls. Write down what the caller can know at decision time and what observation would disprove the proposed rule. Register the comparison before testing the change, following [A5](../../../research/implementation/A5.md) or [B4](../../../research/implementation/B4.md) as appropriate.
3. If a needed distinction lacks evidence, use [$terminal-capabilities-research](../terminal-capabilities-research/SKILL.md) at that gap. If the evidence establishes that the caller cannot distinguish the cases, preserve the uncertainty and explain a useful fallback. A product-name exception cannot recover a missing observation.

Develop on the library's own schedule. rich-js is the first intended consumer. Use the [existing survey](../../../design-docs/01-current-practice.md#where-applications-still-write-their-own-rules) and independent fixtures during development. Defer inspecting its source until the integration trial. Demonstrate several shared needs through the public package before handoff, such as version evidence, colour preferences and underline styles. Publish 0.x for feedback along the way.

## Keep the simple call and the live session compatible

Use the [architecture](../../../design-docs/07-architecture.md) and [observed limits](../../../design-docs/11-foundations.md) to judge the change. Apply the parts the operation needs.

- **Check each operation on its actual path.** Accept supplied environment, stream, terminal description, host and caller evidence. Keep passive checks free of I/O. Trace the writer through formatters and layers to each recipient. Two non-TTY descriptors may share a machine sink. “Just turn colour off” still corrupts JSON if plain diagnostics reach that sink.
- **One explanation.** Keep observed support, current state, permissions, intent and recommended action distinct. Preserve scope, provenance, conflicting evidence and corrections. Show which rule or override changed the recommendation. Derive terse and detailed answers together. Scope version claims to tested builds and configurations.
- **One input owner.** Let the host opt into bounded queries through its existing dispatcher. Check the return path and readiness when the host commits the write. Preserve unrelated keys and paste exactly once. Exercise cancellation, late answers, client replacement and cleanup where relevant. A new renderer can inherit an old reply even when its predecessor released every listener. Check the next reader and invalidate stale client evidence.
- **Keep rendering separable.** Detection can encode its queries. Keep effect generation and restoration fixtures removable. The caller chooses what to emit.

Support Node 20 and newer and a browser without `process` through the same public entry point. Keep imports free of ambient reads and side effects. Exclude Node built-ins and runtime dependencies from the shipped graph.

## Prove the outcome through the installed package

Exercise the public decision, reason and fallback against a positive case, a near miss and an unknown or conflicting case. Force relevant timing interleavings deterministically. Compare the recommendation to an independent observation at the recipient. For a link, a multiplexer may rewrite its ID while preserving its target. Check the intended label and destination. Test activation separately if promised.

Run the relevant study readers and counterexamples. Use `npm ci` for a fresh checkout, then `npm test` and `npm run test:packed` on Node 20 and a current Node with Chrome. The [packed check](../../../scripts/packed.mjs) installs the archive, compiles a typed caller and exercises the shipped module graph. Record the tested versions, archive digest, outcomes and limits in the implementation study. Update the example the adopter will actually use.

For adoption trials, record the heuristics, timing rules and workarounds the caller still needs. If field behaviour disagrees, preserve the counterexample, revisit the comparison and bring it back as an acceptance test. Keep the ticket open until the agreed outcome is demonstrated or its scope genuinely changes. Record review, merge and verification in Lit when they happen.

## When delivering a release

Follow the [release policy](../../../PROJECT.md#releases) and [package procedure](../../../README.md#releases). Publish experimental 0.x releases for feedback without a stability or backwards compatibility promise. Set `releaseChange` to `behaviour` for a minor bump, including a fix that changes an answer, or `maintenance` for a patch. Update the manifest and lockfile relative to the release commit's parent. **Only Brandon can authorise 1.0.**

For an authorised publish, verify the clean merged commit against its `v<version>` tag on `origin` with `npm run release:check`. Publish the verified artifact. Check the public archive digest, lockfile URL and integrity, and test a credential-free install with an empty cache. Check both the exact version and what an unversioned install actually gets. An accepted upload can appear later or leave `latest` behind. Check registry state before retrying. Keep publication outstanding in Lit while authentication or registry verification is incomplete.
