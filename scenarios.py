"""Check that a compiled provider tree still states the obligations pstack-t3 relies on.

Callable: check_scenarios(tree, provider) reads the tree's Markdown and raises ValueError.
Self-test: python3 scenarios.py <cursor/plugins checkout>
"""

import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

NATIVE = {
    "codex": r"`spawn_agent` \(then wait for it\)",
    "claude": r"`Agent` tool \(`run_in_background: false`\)",
    "opencode": r"`task` tool",
}
EXPLORE = {"codex": "`spawn_agent`", "claude": "`Agent` tool", "opencode": "`task` tool"}
ONLY_IN = {
    "codex": r"\bspawn_agent\b|\bupdate_plan\b|\brequest_user_input_async\b",
    "claude": r"`Agent`|\bAskUserQuestion\b|\bTodoWrite\b|\bTaskCreate\b",
    "opencode": r"`task` tool|`question` tool|\btodowrite\b",
}
NEGATION = re.compile(r"\b(?:never|not|cannot|avoid|skip|without)\b|n't\b", re.I)
MODE = "skills/poteto-mode/SKILL.md"
PAUSE = "skills/poteto-mode/playbooks/pause-safely.md"
SHIP = "skills/poteto-mode/playbooks/shipping.md"
SETUP = "skills/setup-pstack/SKILL.md"
SWARM = "skills/swarm/SKILL.md"
HOW = "skills/how/SKILL.md"
ARENA = "skills/arena/SKILL.md"
AUTO = "skills/poteto-mode/playbooks/autonomous-run.md"
FULL = "skills/poteto-mode/playbooks/autopilot-full.md"
INTERROGATE = "skills/interrogate/SKILL.md"
MINE = "skills/automate-me/SKILL.md"
BOT = "skills/make-bot-ui/SKILL.md"
UPKEEP = "skills/maintain-verification-skill/SKILL.md"
FORMAL = "skills/maintain-formal-verification-skill/SKILL.md"
QUESTION = {
    "codex": "`request_user_input_async` when listed",
    "claude": "`AskUserQuestion`",
    "opencode": "`question`",
}
FOLDERS = r"`\.\{agents,claude,codex,cursor,opencode\}/skills/`"
NO_SWITCH = r"^never switch a user-selected provider or model without permission"

OBLIGATIONS = [
    (PAUSE, "pause stops at a safe boundary", r"^(?:1\. )?stop at a safe boundary"),
    (PAUSE, "pause starts nothing new", r"^start nothing new"),
    (PAUSE, "pause cancels children", r"\bcancel\b.*(?:subagents|children).*`task_cancel`"),
    (PAUSE, "pause deletes heartbeats", r"\bdelete\b.*heartbeats.*`delete_scheduled_task`"),
    (PAUSE, "pause unwatches PRs", r"`unwatch_pull_request`.*\bPRs?\b"),
    (
        SHIP,
        "merge pins the verified head",
        r"`pull_request_merge` and `expectedHeadSha` set to the verified head\b"
        r".*`gh pr merge <pr> --squash --match-head-commit <verified-head>`",
    ),
    (
        SHIP,
        "verified head is current and revalidated",
        r"^the verified head is the PR's current head SHA, once its verdict covers that SHA .*patch-id",
    ),
    (SHIP, "old verdict SHA is not pinned", r"never pin the old verdict SHA"),
    (SHIP, "old verdicts are compared with the head", r"`git patch-id` at the verdict SHA.*current head"),
    (SHIP, "shipping watches PRs to merge", r'`watch_pull_request`.*`until: "merged"`'),
    (
        MODE,
        "T3 delegates cross-provider and separate-checkout work",
        r"^use `delegate_task` for .*another provider.*separate checkout",
    ),
    (MODE, "re-checks use a fresh delegate", r"re-checks? always .*fresh `delegate_task`"),
    (
        SWARM,
        "swarm workers are isolated T3 delegates",
        r'workers with `delegate_task`.*`mode: "async"`.*`isolation: "worktree"`',
    ),
    (
        MODE,
        "capabilities are read before delegating",
        r"`orchestrator_capabilities`.*before the first `delegate_task`",
    ),
    (MODE, "models are checked before use", r"check every model.*`orchestrator_capabilities` before"),
    (
        MODE,
        "rejected models are not retried",
        r"`orchestrator_capabilities` does not list .*never pass it again",
    ),
    (MODE, "unavailable models are reported", r"^report an unavailable provider or model"),
    (MODE, "chosen models are not switched", NO_SWITCH),
    (ARENA, "arena does not switch models", NO_SWITCH),
    (SWARM, "swarm does not switch models", NO_SWITCH),
    (AUTO, "autonomous runs ask nothing", r"^never ask a question, by tool or in chat\.$"),
    (AUTO, "PR waits use no heartbeat", r"^never use a heartbeat to wait on a PR\.$"),
    (FULL, "audit leaves PRs to the watch", r"audit heartbeat.*leaves PR waits to `watch_pull_request`"),
    (
        INTERROGATE,
        "uncommitted work is saved before delegating",
        r"before you delegate, save `git diff --binary HEAD` as a patch outside the checkout.*untracked files",
    ),
    (
        INTERROGATE,
        "adversary gets absolute patch paths",
        r"^give each adversary that SHA and the absolute paths of the patch and the files",
    ),
    (
        INTERROGATE,
        "adversary applies and verifies the patch",
        r"^right after it reads worker\.md, it runs `git switch --detach <sha>`"
        r".*`git apply --index`.*verifies that `git diff --binary HEAD` matches",
    ),
    (
        INTERROGATE,
        "adversary blocks on a failed patch",
        r"^if any step fails, it reports `BLOCKED` and stops",
    ),
    (
        SETUP,
        "Codex panel seat keeps its own effort",
        r"entry in a panel role takes its own target.*`large` keeps `codex:\S+ xhigh`"
        r".*`medium` writes `codex:\S+ high`.*`small` writes `codex:\S+ medium`",
    ),
    (SETUP, "other panel seats start at high", r"^every other default panel seat starts at `high`"),
    (BOT, "bot UI defaults to localhost", r"^bind to localhost by default"),
    (BOT, "tailnet needs a user request", r"^do this section only when the user asks for tailnet access"),
    (
        MODE,
        "generated skills are found in every folder",
        rf"^search {FOLDERS}.*absolute path of its `SKILL\.md`",
    ),
    (UPKEEP, "upkeep searches every folder", rf"`verify-\*`; search {FOLDERS}"),
    (UPKEEP, "upkeep children get absolute paths", r"each given the absolute paths of .*`SKILL\.md`"),
    (FORMAL, "formal upkeep searches every folder", rf"search {FOLDERS} and find it by what it does"),
    (SETUP, "setup finds verify skills", rf"`verify-\*` skill in any of {FOLDERS}"),
    (SETUP, "setup finds formal skills", rf"project skill in any of {FOLDERS} that runs"),
    (SETUP, "setup offers only listed models", r"^use only listed targets"),
    (SETUP, "setup needs a runnable provider", r"`canRunChildTask` is true"),
    (SETUP, "setup asks when a model is unavailable", r"not available, stop and ask"),
]

FORBIDDEN = [
    (
        "*.md",
        "switches model",
        r"(?:nearest|closest) (?:valid slug|listed model)|fall back to the role's line",
    ),
    ("*.md", "merges without a pinned head", r"`gh pr merge(?![^`]*--match-head-commit)"),
    (
        AUTO,
        "offers a question",
        r"request_user_input_async|AskUserQuestion|`question`|question tool|plain chat",
    ),
    (INTERROGATE, "copies into a child's worktree", r"copy [^.]*into each worktree"),
]


def sentences(path: Path) -> list[str]:
    if not path.is_file():
        raise ValueError(f"{path}: missing")
    text = path.read_text().replace("**", "")
    text = re.sub(r"\n(?!\s*(?:\n|[-*#>|`]|\d+\. ))", " ", text)
    return [s.strip() for s in re.split(r"\n|(?<=[.!?])\s+(?=[A-Z`])", text)]


def check_scenarios(tree: Path, provider: str) -> None:
    if provider not in NATIVE:
        raise ValueError(f"unknown provider {provider!r}")
    native = [
        (
            MODE,
            "native child uses this provider's tool",
            rf"^use .*{NATIVE[provider]} only when .*own provider",
        ),
        (
            HOW,
            "read-only child uses this provider's tool",
            rf"read-only subagent with .*{EXPLORE[provider]}",
        ),
        (
            MINE,
            "mode interview uses this provider's tool",
            rf"^ask structured .*questions with {QUESTION[provider]}",
        ),
    ]
    if provider == "claude":
        native.append(
            (HOW, "read-only child runs in the foreground", r'"Explore"`, `run_in_background: false`')
        )
    for rel, label, pattern in OBLIGATIONS + native:
        negated = NEGATION.search(pattern)
        if not any(
            re.search(pattern, s, re.I) and (negated or not NEGATION.search(s))
            for s in sentences(tree / rel)
        ):
            raise ValueError(f"{tree / rel}: {provider}: lost obligation: {label}")
    for glob, label, pattern in FORBIDDEN:
        for path in sorted(tree.glob(glob if "/" in glob else f"**/{glob}")):
            if found := re.search(pattern, path.read_text(), re.I):
                raise ValueError(f"{path}: {provider}: {label}: {found[0]}")
    for path in sorted(tree.rglob("*.md")):
        for other, tools in ONLY_IN.items():
            if other != provider and (found := re.search(tools, path.read_text())):
                raise ValueError(f"{path}: {provider}: wrong provider tool {found[0]} ({other})")


MUTATIONS = [
    (PAUSE, "Stop at a safe boundary.", "", "safe boundary"),
    (PAUSE, "Start nothing new.", "", "starts nothing new"),
    (PAUSE, " with `task_cancel`", "", "cancels children"),
    (PAUSE, "Cancel any nested", "Do not cancel any nested", "cancels children"),
    (PAUSE, " with `delete_scheduled_task`", "", "deletes heartbeats"),
    (PAUSE, "`unwatch_pull_request`", "`watch_pull_request`", "unwatches PRs"),
    (SHIP, " and `expectedHeadSha` set to the verified head", "", "pins the verified head"),
    (SHIP, "set to the verified head", "set to the verdict's head", "pins the verified head"),
    (SHIP, " --match-head-commit <verified-head>", "", "pins the verified head"),
    (SHIP, "<verified-head>", "<reviewed-sha>", "pins the verified head"),
    (
        SHIP,
        "Read the PR back",
        "Or run `gh pr merge <pr> --squash`. Read the PR back",
        "without a pinned head",
    ),
    (
        SHIP,
        ", once its verdict covers that SHA",
        ", whether or not its verdict covers that SHA",
        "revalidated",
    ),
    (SHIP, "never pin the old verdict SHA", "pin the old verdict SHA", "not pinned"),
    (SHIP, "Compare `git patch-id`", "Do not compare `git patch-id`", "old verdicts"),
    (SHIP, '`until: "merged"`', "", "watches PRs"),
    (MODE, "Use `delegate_task` for", "Use native tools for", "T3 delegates"),
    (MODE, "create a fresh `delegate_task`", "reuse the child", "fresh delegate"),
    (MODE, ", before the first `delegate_task`", "", "capabilities are read"),
    (MODE, "Check every model and option", "Never check a model or option", "checked before use"),
    (MODE, "never pass it again", "retry it", "not retried"),
    (MODE, "Report an unavailable provider or model.", "", "are reported"),
    (MODE, "Never switch a user-selected", "Switch a user-selected", "not switched"),
    (
        MODE,
        "Report an unavailable",
        "Use the closest listed model. Report an unavailable",
        "switches model",
    ),
    (ARENA, "Never switch a user-selected", "Switch a user-selected", "arena does not switch"),
    (SWARM, "Never switch a user-selected", "Switch a user-selected", "swarm does not switch"),
    (AUTO, "Never ask a question, by tool or in chat.", "", "ask nothing"),
    (AUTO, "by tool or in chat.", "by tool.", "ask nothing"),
    (
        AUTO,
        "Never ask a question, by",
        "Ask in plain chat. Never ask a question, by",
        "offers a question",
    ),
    (AUTO, "Never use a heartbeat to wait on a PR.", "Use a heartbeat to wait on a PR.", "no heartbeat"),
    (FULL, " and leaves PR waits to `watch_pull_request`", "", "audit leaves PRs"),
    (INTERROGATE, "before you delegate, save", "after you delegate, save", "saved before"),
    (INTERROGATE, "the absolute paths of", "the names of", "absolute patch paths"),
    (INTERROGATE, "Right after it reads worker.md, it", "You", "applies and verifies"),
    (INTERROGATE, "verifies that", "assumes that", "applies and verifies"),
    (INTERROGATE, "reports `BLOCKED` and stops", "carries on", "blocks on"),
    (INTERROGATE, "Spawn each", "Copy the changes into each worktree. Spawn each", "copies into"),
    (BOT, "Bind to localhost by default.", "Bind to `0.0.0.0` by default.", "defaults to localhost"),
    (BOT, "Do this section only when the user asks for tailnet access.", "", "tailnet needs"),
    (MODE, "the absolute path of its `SKILL.md`", "its name", "every folder"),
    (UPKEEP, "agents,claude,", "", "upkeep searches"),
    (UPKEEP, ", each given the absolute paths of", " for", "upkeep children"),
    (FORMAL, "agents,claude,", "", "formal upkeep"),
    (SWARM, '`isolation: "worktree"`', '`isolation: "shared"`', "isolated T3 delegates"),
    (SETUP, "Use only listed targets.", "", "only listed models"),
    (SETUP, "`canRunChildTask` is true", "`canRunChildTask` is false", "runnable provider"),
    (
        SETUP,
        "`medium` writes `codex:gpt-6.3-astra high`",
        "`medium` writes `codex:gpt-6.3-astra medium`",
        "own effort",
    ),
    (SETUP, "Every other default panel seat starts at `high`.", "", "start at high"),
    (SETUP, "`verify-*` skill in any of", "`verify-*` skill near", "finds verify"),
    (SETUP, "project skill in any of", "project skill near", "finds formal"),
    (SETUP, "stop and ask again", "use another", "asks when"),
]


def self_test(source: Path) -> None:
    from build import PROVIDERS, compile_tree
    from integrity import approved

    if set(PROVIDERS) != set(NATIVE):
        raise ValueError(f"scenarios cover {sorted(NATIVE)}, build has {sorted(PROVIDERS)}")
    with TemporaryDirectory() as tmp:
        for provider in PROVIDERS:
            tree = Path(tmp) / provider
            compile_tree(source, tree, provider, "/opt/pstack", repairs=approved()["repairs"])
            check_scenarios(tree, provider)
            own = EXPLORE[provider]
            wrong = next(tool for name, tool in EXPLORE.items() if name != provider)
            cases = MUTATIONS + [
                (MODE, own, wrong, "native child"),
                (HOW, own, wrong, "read-only child"),
                (MINE, "choice questions with ", "choice questions with the ", "mode interview"),
                (
                    PAUSE,
                    "Start nothing new.",
                    f"Start nothing new. Use the {wrong}.",
                    "wrong provider tool",
                ),
            ]
            if provider == "claude":
                cases.append((HOW, ", `run_in_background: false`", "", "foreground"))
            for rel, old, new, expected in cases:
                path = tree / rel
                original = path.read_text()
                if old not in original:
                    raise ValueError(f"{provider}: mutation text is gone from {rel}: {old}")
                path.write_text(original.replace(old, new))
                try:
                    check_scenarios(tree, provider)
                except ValueError as error:
                    if expected not in str(error):
                        raise ValueError(f"{provider}: expected {expected!r}, got: {error}") from error
                else:
                    raise ValueError(f"{provider}: undetected mutation in {rel}: {old!r} -> {new!r}")
                path.write_text(original)
            print(f"{provider}: clean tree passes, {len(cases)} mutations caught")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    self_test(Path(sys.argv[1]).resolve())
