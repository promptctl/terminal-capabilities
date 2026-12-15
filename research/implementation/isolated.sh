#!/bin/sh
# [LAW:verifiable-goals] Compare the same toolchain with all research files absent.
set -eu
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cp -R README.md package.json package-lock.json tsconfig.json scripts src test "$scratch"
ln -s "$PWD/node_modules" "$scratch/node_modules"
npm pack --silent --pack-destination "$scratch" > "$scratch/packed"
archive=$(cat "$scratch/packed")
(
    cd "$scratch"
    test ! -e research
    mkdir result
    npm run test:packed
    npm pack --silent --pack-destination result
    cmp "$archive" "result/$archive"
)
