#!/usr/bin/env bash
set -eu
[[ $1 =~ ^[0-9a-f]{40}$ && $2 =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
printf '{"plugins":"%s","t3":"%s"}\n' "$1" "$2" > upstream.json
[[ $3 =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
printf '{"private":true,"license":"MIT","dependencies":{"pele":"%s"}}\n' "$3" > package.json
bun install --ignore-scripts --lockfile-only
