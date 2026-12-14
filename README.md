# pstack for T3 Code

Choose `$pstack-poteto-mode` in a new T3 Code conversation. Use `$pstack-setup-pstack` to choose models and `$pstack-poteto-help` for the catalog. Claude Code also accepts `/pstack-poteto-mode`. The prefix keeps pstack's teaching and test workflows separate from other skills.

## Install

Use Linux or WSL with Python 3.12, PyYAML, Git, Bash, Bun, Node, mise, gh, jq, ripgrep and FFmpeg. Install the providers you intend to use. Run as the account that runs T3 Code.

```sh
git clone --branch stable --single-branch https://github.com/andrewesweet/pstack-t3.git
cd pstack-t3
python3 install.py
python3 install.py --check
python3 probe.py
```

For a Windows profile managed from Ubuntu-24.04, append `--windows-home /mnt/c/Users/NAME` to both install commands and run the probe again with that option. The Windows probe expects the host-up launchers and T3 OpenCode settings. Windows receives real files. Use WSL for bundled POSIX scripts. Translate their file arguments with wslpath. The scripts share the Linux toolchain.

The installer writes provider-specific entries under `~/.claude/skills`, `~/.codex/skills` and `~/.config/opencode/skills`. It stages complete trees under `~/.local/share/pstack-t3` and checks for conflicting personal skills before publishing. Each entry points to its own release. Older releases stay available to running tasks. The manifest records file digests and upstream revisions. Run the installer again to repair drift. The probe asks the provider inventories for each skill without sending a prompt to a model.

## Updates

A daily GitHub Actions run checks the current stable T3 tool contracts, compiles the upstream trees, installs dependencies, and exercises the watcher, a failing TLA+ model, SVG output and recovery. Only the publish job can advance `stable`. It never runs upstream scripts. A failed build leaves the last published revision available. Pull `stable` with `git pull --ff-only` and rerun the installer. Fleet installs do both through the pstack-t3 user timer. Check `journalctl --user -u pstack-t3.service` after a missed update.

[Cursor's plugins](https://github.com/cursor/plugins) supply pstack and the team kit's deslop, control-cli and control-ui skills at one commit. The compiler includes their licenses and translates Markdown, agent briefs and playbooks. The portable create-skill workflow replaces Cursor's built-in authoring skill. The watcher's Bun lock supplies Commander. The statechart source specifies Java and the checksum for TLC. Lean support uses the upstream platform-specific checksum and downloads the compiler on first use. Pele renders the charts. Credentials, project-specific tools and access to model providers remain local.

## Test a change

Clone cursor/plugins at the revision in [upstream.json](upstream.json) and run `python3 test.py /path/to/plugins`. The test uses a disposable profile and the local mise cache. Changes that introduce a new Cursor tool or dependency may need a new translation before the update can publish.
