# pstack for T3 Code

[Lauren Tan's pstack](https://github.com/cursor/plugins/tree/main/pstack) assumes
Cursor tools, commands and file paths. Copying its skills into T3 Code can leave
an agent looking for a missing tool or the wrong playbook.

This adapter translates those instructions for Claude Code, Codex and OpenCode.
It installs each skill in the provider's own catalogue with its scripts and
dependencies. The [daily update check](docs/design.md#what-can-ship-automatically)
holds changes that might alter a workflow until they pass review.

If pstack is already installed, start a new T3 conversation and select
`$pstack-poteto-help` to browse the skills or `$pstack-poteto-mode` to start work.

## Documentation

- [Run your first skill (tutorial)](docs/first-skill.md)
- [How to install, update or repair pstack](docs/installation.md)
- [How to test a change and review new licences](docs/maintenance.md)
- [Look up commands, paths and dependencies (reference)](docs/reference.md)
- [How the adapter keeps skills and scripts together](docs/design.md)

The adapter uses the [MIT licence](LICENSE). See [upstream credits and licences](docs/licences.md).
