# terminal-capabilities

We investigate which terminal operations work, along which paths and under which conditions. We publish the questions, methods, tools and evidence so anyone can check the findings or build on them.

Start with the [project brief](PROJECT.md), [replay a real investigation](research/README.md) or explore the [research and design](design-docs/README.md).

## Verify the package

Use Node 20 or newer and npm. Run `npm ci` and `npm test`. With Google Chrome installed, run `npm run test:packed` under both Node 20 and a current Node. This builds a fresh archive, installs it offline in a disposable project, type-checks a consumer and loads the shipped ESM graph in Node and Chrome. See the [A1 protocol](research/implementation/A1.md). Only the root entry is public. It has no runtime dependencies and reads nothing at import.

## Releases

The 0.x API may change without compatibility guarantees. For each squash commit, review `releaseChange` in package.json and update the lockfile with the version. Use `behaviour` for a minor bump (including fixes that change an answer) or `maintenance` for a patch. A release commit must carry the next version relative to its parent.

Run `npm run release:check` from the clean release checkout. The publish hook checks that the matching `v<version>` tag on origin points to that commit and runs both suites. Neither test command publishes or tags the project. The 0.x workflow refuses stable releases. Version 1.0 requires explicit project owner authorisation.
