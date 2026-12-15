# Test an adapter change

Use the [installation prerequisites](reference.md#prerequisites) in a development
checkout. The tests use a temporary home for the skill files and reuse your
mise cache.

## Reproduce the pinned build

1. From the repository root, fetch the exact plugins commit.

   ```sh
   plugins=$(mktemp -d)
   git -C "$plugins" init -q
   rev=$(jq -r .plugins upstream.json)
   git -C "$plugins" fetch --depth=1 https://github.com/cursor/plugins.git "$rev"
   git -C "$plugins" checkout -q --detach FETCH_HEAD
   ```

2. Run `python3 test.py "$plugins"`. Check that it exits successfully.
3. If a translation fails, compare the reported path with its source in
   `$plugins`. Update [the translation rules](../adapt.py) and add a check to
   [the installation tests](../test.py).
4. Run the tests again. For changes to provider discovery, also
   [check the provider catalogue](installation.md#check-the-provider-catalogue)
   on a test profile.

## Review an upstream licence change

1. Open the failed [Test and publish run](https://github.com/andrewesweet/pstack-t3/actions).
   Identify the component and revision from the log.
2. Compare its manifest, full licence and any additional notices with
   [the reviewed texts](../LICENSES). Check embedded credits such as the
   Lucide icon notice in Pele.
3. Confirm that the proposed terms permit the intended use and distribution.
   If the terms are unclear, keep the previous release pending review.
4. For an approved change, retain the complete upstream notice. Update the
   [credits](licences.md) and the [installer checks](../install.py) as needed.
   Keep `LICENSE.pstack-t3` with any skill folder you redistribute.
5. Test the proposed dependencies with the [release workflow](../.github/workflows/update.yml)
   on a pull request. Check the generated notices before merging.

## Investigate a held update

1. Find the `Held pstack update` issue and open its workflow log. Check the
   candidate, reason and changed paths. A `review-required` result can appear
   during the initial 24-hour wait.
2. Compare the candidate with the plugins revision in the published
   [manifest](../release.json). Include all intervening changes.
3. For a missing match, inspect the source sentence and its surrounding
   requirements. Check the output in all three providers and both layouts.
4. For a translation fix, add a failing case to [the scenarios](../scenarios.py).
   Update the adapter on the pinned source first. Pushes and pull requests
   use that pin even while the upstream tip is on hold.
5. To adopt a reviewed change, update `upstream.json` and check out that exact
   cursor/plugins commit. Review each existing repair against the new text.
   If upstream restored the original text or changed a repaired line,
   remove that stale entry from `release.json` before sealing. Check how
   the new source translates. For a dependency change, update the licences
   and Bun locks as needed.
6. Rebuild the manifest only after reviewing the changes. From the repository
   root, run the checks below with `plugins` set to the checkout path.

   ```sh
   python3 gate.py seal "$plugins"
   git diff -- release.json upstream.json
   python3 scenarios.py "$plugins"
   python3 test_metadata.py "$plugins"
   python3 test_drift.py "$plugins"
   python3 test.py "$plugins"
   ```

7. Review the changed hashes and repairs with the code. After publication,
   confirm the release reached `stable` and close the issue.
8. To roll back, restore the previous reviewed pins, adapter and manifest
   in a new commit. Keep the branch history intact for fast-forward updates.

## Configure the review host

Use one trusted Linux account with the managed stable checkout. Sign in to
Claude Code and GitHub CLI. The GitHub account must own this repository and
be able to dispatch the update workflow. Keep the checkout clean.

1. Run the calibration whenever you change models or review prompts.
   It makes live model calls using your Claude subscription.

   ```sh
   cd ~/.local/share/pstack-t3/adapter
   python3 review.py
   ```

2. Check that the editorial example passes and all three adverse examples
   fail. Install the timer on the review host only.

   ```sh
   mkdir -p ~/.config/systemd/user
   cp systemd/pstack-t3-review.* ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user enable --now pstack-t3-review.timer
   systemctl --user start pstack-t3-review.service
   ```

3. Check `journalctl --user -u pstack-t3-review.service`. Review records live
   under `~/.local/state/pstack-t3/`. Each filename uses the key in the
   corresponding issue. Treat record contents as untrusted model output.
4. An explicit rejection ends automatic review for that candidate. A timeout,
   invalid response or failed dispatch can retry on the next run. If a dispatch
   fails to reach stable, the host can review again after the ticket expires.
   The host allows three attempts in total to limit repeated model calls.
5. After repeated failures, check the service journal and workflow logs.
   Resolve the cause and move only the affected record aside before starting
   the service again. This restarts the waiting period.
