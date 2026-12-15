# How the adapter keeps skills and scripts together

A pstack skill can send an agent to another skill, a playbook or a helper
script. For example, poteto-mode refers to the PR watcher and Cursor Team
Kit's cleanup workflow. Copying only the entry file breaks those references.

## One upstream revision, three provider trees

The adapter takes pstack and Cursor Team Kit from the same cursor/plugins
commit. It translates Cursor instructions for each provider. For example,
a lookup of previous conversations uses T3 thread tools. Delegation can use
the provider's native subagent tool or T3's `delegate_task` for another provider.

T3 gets its skill catalogue from the selected provider. Each provider sees
its own entry files. The `pstack-` prefix lets `pstack-tdd` and `pstack-teach`
coexist with unrelated skills named `tdd` and `teach`. The original names
remain inside the release so sibling references still resolve.

## Why releases have separate directories

The installer builds each tree in a staging directory. It checks for
conflicting personal files before it publishes any entries. Each entry
points to its release by absolute path. Existing conversations can still
follow older paths after an update because the installer keeps earlier releases.

Windows receives files it can read directly. Its scripts use the same WSL
toolchain as the Linux profile. This avoids a second installation of Java
and the model checker, but Windows needs WSL to run those scripts.

## What a passing build proves

The [workflow](../.github/workflows/update.yml) checks selected tool names
and source paths in the latest stable T3 release. It compiles the skills
and checks references, licences and known Cursor instructions. The tests run
the PR watcher help command, exercise a model with a known counterexample,
render an SVG and check recovery from a damaged installation.

The publishing job verifies the tested dependency lock before it advances
`stable`. A failed test leaves the previous release in place. These checks
cannot predict how a model will interpret every instruction. The
[provider probe](installation.md#check-the-provider-catalogue) checks what
each local provider actually lists.
