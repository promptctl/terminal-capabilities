import {rmSync} from 'node:fs'

// [LAW:one-source-of-truth] Deleted source modules must disappear from the next tarball.
rmSync(new URL('../dist/', import.meta.url), {recursive: true, force: true})
