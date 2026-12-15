# Clipboard access in an isolated host

## Q11.1

Do read and write permission vary independently? Can the sender tell an empty selection from a withheld answer or failed write?

## M11.1

Use a real terminal parser with an explicitly private, memory-only clipboard adapter. No access to the desktop clipboard. Seed synthetic empty and non-empty states. Under the same engine and adapter vary read and write grants independently. Include blocked and unsupported handlers, an absent provider and a filter that withholds sequences before parsing. A matched request can fail at the route, handler, permission check or provider.

Compare the writer’s observable class of response, callbacks, policy events, any prompt and independently measured provider mutation. Use positive reads, writes and a separate parser round trip, together with a negative control which leaves the state unchanged. Clear the provider, dispose the terminal and verify release for every arm. Reject failed setup, unexpected callbacks or cleanup. Retain operation classes, lengths or equality results only. Never serialize contents or payloads. Scope findings about permission to the tested policy.
