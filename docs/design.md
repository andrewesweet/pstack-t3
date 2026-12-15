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

## What can ship automatically

A punctuation edit can stop an exact match. A new restriction in a section the
adapter replaces can disappear even if every output byte stays the same. The
[update workflow](../.github/workflows/update.yml) compares the candidate with
the last published inputs. If an update stalls, the next comparison still
includes the held changes.

| Change | Decision |
| --- | --- |
| Only unrelated plugins changed | Skip the release and model calls. |
| Only plugin version labels or the T3 release changed | Run checks. |
| Preserved prose with no new tool references | Request semantic review. |
| Lost match after a small punctuation or spacing edit | Try one repair. |
| Lost instructions, new tools, scripts or metadata | Hold for review. |
| Review fails, times out or lacks evidence | Keep the published release. |

The [manifest](../release.json) records the pins, source fingerprint, rule
trace digest, exact repairs and hashes for Linux and Windows on each provider.
The trace records matched text and offsets at each translation stage. A
changed match blocks automatic approval even if the rule still matches once.

A repair can restore one previously accepted line per affected document.
The candidate line must be unique. The only permitted differences are
spaces between words, apostrophe style within a word and commas before
"and" or "or".
The repaired document must reproduce the previous translation in every layout.
A model cannot write a replacement, a test or Python code.

## How a review works

A separate review host waits at least 24 hours after first seeing a change.
Claude Sonnet 4.6 extracts obligations from the original source diff before
it sees any translations. A fresh Claude Opus 5.5 session checks that analysis
against the source and each distinct translation. Both must return a pass with
quotes the controller can find in the evidence. Large or ambiguous edits
stay on hold.

The models share a vendor and may make the same mistake. The host runs
Claude Code with tools, MCP connections, customisations and session persistence
disabled. It sends public workflow text to the models. The controller alone
uses GitHub credentials. The reviews cannot establish that upstream intent
is safe.

A dispatch from the repository owner carries a two-hour digest tied to the
adapter commit, candidate revision, evidence and outputs. The digest detects
drift. GitHub authenticates the caller. Neither issue comments nor model
responses can override a structural failure.

## What a passing build proves

The test job checks T3 tool declarations and runs tests of the translated
instructions, the watcher, a TLA+ counterexample, SVG rendering and recovery.
The publisher rebuilds the manifest without running upstream helpers. The
installer checks file content against the approved hashes after normalising
installation paths. Earlier releases remain available to active sessions.

The instruction tests check the text an agent receives. A passing test cannot
guarantee the agent will act on it. The [provider probe](installation.md#check-the-provider-catalogue)
checks which skills each provider lists.

An adapter change on `main` can update the pins and manifest after review.
Anyone with write access to that branch can also change the checks.
