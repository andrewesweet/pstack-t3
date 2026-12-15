# Install, update or repair pstack

Run commands as the user who runs T3 Code. Check the
[prerequisites](reference.md#prerequisites) first. If host-up manages your
installation, skip to [managed updates](#run-a-managed-update).

## Install on Linux or WSL

1. Clone the tested branch.

   ```sh
   git clone --branch stable --single-branch https://github.com/andrewesweet/pstack-t3.git
   cd pstack-t3
   ```

2. For Windows, use [the WSL commands](#include-a-windows-profile).
   For Linux or WSL alone, run the following commands.

   ```sh
   python3 install.py
   python3 install.py --check
   ```

3. Look for `Verified` and [check the provider catalogue](#check-the-provider-catalogue).

## Include a Windows profile

In Ubuntu-24.04 on WSL, run these commands from the checkout.
Replace `NAME` with the Windows account folder. Keep the same option on every
install, update and check so both profiles stay on the same release.

```sh
profile=/mnt/c/Users/NAME
python3 install.py --windows-home "$profile"
python3 install.py --check --windows-home "$profile"
python3 probe.py --windows-home "$profile" codex
```

The Windows probe expects the [host-up launcher layout](reference.md#windows).
For the WSL catalogue, run the probe again without `--windows-home`.

## Check the provider catalogue

1. Run the probe for each provider you use. For example, to check Codex, run
   `python3 probe.py codex`. To check all three, run `python3 probe.py`.
2. Look for `missing or duplicated [] legacy []` on each line.
3. If the probe reports a legacy command, identify the old plugin or skill link.
   Disable the old installation in its provider and repeat the probe.
4. Start a fresh T3 conversation and [try a skill](first-skill.md).

## Update or repair a manual installation

1. In your stable checkout, run `git pull --ff-only`.
   Skip the pull to repair the current release.
2. Repeat the install and check commands for your profiles.
3. If the installer reports `Refusing to overwrite`, inspect the named file.
   Move personal work outside the affected skill directory before you retry.
4. Repeat the catalogue check.

## Run a managed update

On a host-up machine, use the user service. For Windows, run these steps in WSL.

```sh
systemctl --user start pstack-t3.service
~/.local/bin/pstack-t3-update --check
systemctl --user list-timers pstack-t3.timer
```

If the service fails, read `journalctl --user -u pstack-t3.service -n 50`.
Run the catalogue check from `~/.local/share/pstack-t3/adapter`.

## Choose models

Select `$pstack-setup-pstack` in T3. Choose from the available models and
review the settings in `~/.config/pstack/models.md` for that profile.
