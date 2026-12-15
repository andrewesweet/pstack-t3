# Commands, paths and dependencies

## Prerequisites

The installer runs on Linux, including WSL. It uses Python 3.12 with PyYAML.
It checks for these commands on `PATH` before installation and verification.

```text
git  rg  jq  gh  bash  bun  node  mise  ffmpeg
```

`rg` comes from ripgrep. The [release workflow](../.github/workflows/update.yml)
tests Bun 1.3.14 and Node.js 24. Installation needs network access for GitHub,
the npm registry and any missing mise tools.

Each provider needs its own installation and credentials. The probe needs
the command for each provider it checks. It reads inventories without sending
a model prompt.

## Commands

| Command | Effect |
| --- | --- |
| `python3 install.py` | Installs or repairs all three provider trees. |
| `python3 install.py --check` | Checks installed files and tools. |
| `python3 probe.py [codex] [claude] [opencode]` | Checks skill catalogues. |
| `python3 test.py PATH` | Tests a cursor/plugins checkout. |
| `$pstack-poteto-help` | Finds a skill or playbook for a task. |
| `$pstack-poteto-mode` | Starts a task with pstack's workflow. |
| `$pstack-setup-pstack` | Configures models for workflow roles. |

Claude Code also accepts `/pstack-poteto-mode`. With no provider names,
the probe checks all three. It exits with status 1 for missing or duplicate
entries, an empty catalogue or a legacy `poteto-mode` command.

## Files

All user paths are relative to the profile's home directory.

| Path | Contents |
| --- | --- |
| `.claude/skills/pstack-*` | Claude Code skills |
| `.codex/skills/pstack-*` | Codex skills |
| `.config/opencode/skills/pstack-*` | OpenCode skills |
| `.config/pstack/models.md` | Shared model choices for this profile |
| `.local/share/pstack-t3/installed.json` | Linux or WSL manifest |
| `.local/share/pstack-t3/<release>/<provider>/` | Provider files |
| `.local/share/pstack-t3/adapter/` | Stable checkout on host-up machines |

The manifest records the active release, upstream revisions, profile paths
and file hashes. Each skill has `SKILL.md` and `LICENSE.pstack-t3`.
For explicit-only skills, Codex also reads `agents/openai.yaml`.
Claude reads `disable-model-invocation` in the skill header. OpenCode
may still choose those skills implicitly.
The [licence reference](licences.md) lists the authors and original notices.

## Windows

The `--windows-home PATH` option takes a WSL path such as `/mnt/c/Users/NAME`.
The installer manages both WSL and Windows. The probe queries only the
Windows profile when this option is present.

The Windows probe reads `bin/claude.cmd`, `bin/codex.cmd` and the OpenCode
binary path in `.t3/userdata/settings.json` for the selected providers.
Windows skills use native paths for files. POSIX scripts run through
`wsl.exe -d Ubuntu-24.04 -- bash -lc` and use WSL paths for arguments.
The `wslpath` command converts Windows paths.

## Runtime dependencies

The adapter includes `control-cli`, `control-ui` and `deslop` from Cursor Team Kit.

| Component | Source |
| --- | --- |
| pstack and Cursor Team Kit | Commit in [upstream.json](../upstream.json) |
| Portable `create-skill` | [Adapter source](../create-skill.md) |
| Commander for the PR watcher | The upstream poteto-mode Bun lock |
| Pele for SVG output | [Adapter Bun lock](../bun.lock) |
| Java and the TLC model checker | Statechart script via mise |
| Lean compiler | First-use download with upstream checksum |

## Update schedule

GitHub Actions checks upstream daily at 04:17 UTC. Pushes and pull requests
build the pinned inputs. The review host checks for prose changes at 03:12 UTC.
See [review setup](maintenance.md#configure-the-review-host).
The host-up user timer checks `stable` at 06:00 and 18:00 local time with up
to 25 minutes of random delay. A persistent timer catches up after downtime.
Windows updates depend on the WSL timer. Manual installations have no timer.
