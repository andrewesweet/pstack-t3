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
