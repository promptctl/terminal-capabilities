# Clipboard access in an isolated host

## Q11.1

Do read and write permission vary independently? Can the sender tell an empty selection from a withheld answer or failed write?

## M11.1

Use a real terminal parser with an explicitly private, memory-only clipboard adapter. No access to the desktop clipboard. Seed synthetic empty and non-empty states. Under the same engine and adapter vary read and write grants independently. Include blocked and unsupported handlers, an absent provider and a filter that withholds sequences before parsing. A matched request can fail at the route, handler, permission check or provider.

Compare the writer’s observable class of response, callbacks, policy events, any prompt and independently measured provider mutation. Use positive reads, writes and a separate parser round trip, together with a negative control which leaves the state unchanged. Clear the provider, dispose the terminal and verify release for every arm. Reject failed setup, unexpected callbacks or cleanup. Retain operation classes, lengths or equality results only. Never serialize contents or payloads. Scope findings about permission to the tested policy.

## F37

In [E32](E32.json), a write-only policy changed the private selection while reading returned an empty value. A read-only policy returned the seed and left the selection unchanged on write. All eight writes looked alike to the writer. Only the following cursor query produced a reply. The provider recorded three successful changes.

| Read outcome | Host policies with this outcome |
| --- | --- |
| Seed returned | Both grants, read-only |
| Empty response frame | Allowed but empty, write-only, both denied, missing provider |
| No response frame before the cursor reply | Handler absent, filtered before parsing |

The xterm.js 6.0.0 clipboard add-on 0.2.0 handled OSC 52. This **adapter** returns empty on denial or missing provider and discards refused writes. The adapter makes synchronous decisions without prompting. It never connects to a desktop selection. This explains the collisions under this policy. It tells us nothing about another browser’s permission UI. Each operation started from a separate seed. Only response classes, provider events, equality checks, cleanup and control results survived.

A2 and C7 should distinguish a declared implementation from the route, directional grant and observed effect. A passive host declaration can state policy for that selection and lifetime. Silence cannot establish success or denial. A read-back request would require its own authorisation.

From the root run `python3 -I research/foundations/clipboard/read.py research/foundations/clipboard/E32.json`. To collect anew, install Chrome and run `npm ci --prefix research/foundations --ignore-scripts`, then `node research/foundations/clipboard/collect.mjs > new.json`. See [the excluded pilot](failed/no-uuid.json) and its [collector](https://github.com/promptctl/terminal-capabilities/tree/d7de239eb2928145950c588f50fdce58c9b2bcf7/research/foundations/clipboard). The blank page lacked randomUUID. No operation was attempted, the browser closed and the replacement uses getRandomValues.
