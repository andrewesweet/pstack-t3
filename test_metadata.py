"""Check frontmatter validation and explicit-only publishing in disposable profiles.

Usage: python3 test_metadata.py <cursor/plugins checkout>
Also asks Codex what it lists and what it offers the model, when codex is on PATH.
"""

import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from build import MARK, POLICY, PROVIDERS, compile_tree, split
from install import check_entries, entries, owned, publish, run
from integrity import approved
from probe import inventory

SKILL = "pstack/skills/tdd/SKILL.md"
AGENT = "pstack/agents/poteto-agent.md"
FLAG = "disable-model-invocation: true\n"
REJECTED = [
    (SKILL, FLAG, FLAG + "allowed-tools: Bash\n", "unknown frontmatter fields ['allowed-tools']"),
    (SKILL, FLAG, FLAG + "Disable-Model-Invocation: true\n", "unknown frontmatter fields"),
    (SKILL, FLAG, FLAG + "disable-model-invocation: false\n", "duplicate frontmatter field"),
    (SKILL, FLAG, FLAG + '"name": tdd\n', "duplicate frontmatter field 'name'"),
    (SKILL, FLAG, FLAG + "<<: {disable-model-invocation: false}\n", "key '<<' is not a string"),
    (SKILL, FLAG, FLAG + "1: one\n", "key '1' is not a string"),
    (SKILL, FLAG, 'disable-model-invocation: "false"\n', "unexpected value 'false'"),
    (SKILL, FLAG, "disable-model-invocation: 1\n", "unexpected value 1"),
    (SKILL, FLAG, "disable-model-invocation:\n", "unexpected value None"),
    (SKILL, FLAG, FLAG + "paths: '**/*.ts'\n", "'paths' has unexpected value"),
    (SKILL, FLAG, FLAG + "paths: [1]\n", "'paths' has unexpected value"),
    (SKILL, FLAG, FLAG + "icon: [crown]\n", "'icon' has unexpected value"),
    (SKILL, FLAG, FLAG + "color: : bad\n", "invalid frontmatter"),
    (SKILL, "name: tdd\n", "", "missing frontmatter field 'name'"),
    (SKILL, "name: tdd\n", "name: [tdd]\n", "'name' has unexpected value"),
    (SKILL, "---\nname: tdd\n", "name: tdd\n", "missing or unterminated frontmatter"),
    (AGENT, "is_background: true\n", "is_background: true\nreadonly: true\n", "fields ['readonly']"),
    (AGENT, "is_background: true\n", "is_background: true\nis_background: false\n", "duplicate"),
    (
        AGENT,
        "is_background: true\n",
        "is_background: sometimes\n",
        "'is_background' has unexpected value",
    ),
    (AGENT, "name: poteto-agent\n", "", "missing frontmatter field 'name'"),
]


def rejects(expected, action, *args):
    try:
        action(*args)
    except ValueError as err:
        assert expected in str(err), f"expected {expected!r}, got: {err}"
    else:
        raise AssertionError(f"Accepted input that should fail with {expected!r}")


def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, f"{old!r} is not unique in {path}"
    path.write_text(text.replace(old, new))


def check_validation(source, tmp):
    tree = tmp / "tree"

    def build():
        shutil.rmtree(tree, ignore_errors=True)
        compile_tree(source, tree, "codex", "/opt/pstack")

    for rel, old, new, expected in REJECTED:
        path = source / rel
        original = path.read_text()
        replace(path, old, new)
        rejects(expected, build)
        rejects(rel.removeprefix("pstack/"), build)
        path.write_text(original)

    path = source / SKILL
    original = path.read_text()
    replace(path, "name: tdd\n", "name: tdd\ncolor: a --- b\n")
    build()
    assert (tree / "skills/tdd" / POLICY).is_file()
    path.write_text(original)

    upstream = source / "pstack/skills/tdd" / POLICY
    upstream.parent.mkdir()
    upstream.write_text("interface: {}\n")
    rejects("Review upstream Codex metadata", build)
    shutil.rmtree(upstream.parent)
    build()
    print(f"validation: {len(REJECTED)} malformed inputs rejected")


def check_output_and_get_explicit_skills(source, release):
    explicit = set()
    for provider in PROVIDERS:
        for skill in (release / provider / "skills").glob("*/SKILL.md"):
            name = skill.parent.name
            upstream = [
                source / plugin / "skills" / name / "SKILL.md" for plugin in ("pstack", "cursor-team-kit")
            ]
            upstream = next((path for path in upstream if path.is_file()), None)
            flagged = bool(upstream and split(upstream.read_text())[0].get("disable-model-invocation"))
            if flagged:
                explicit.add(name)
            fields = {"name", "description"}
            if flagged and provider == "claude":
                fields.add("disable-model-invocation")
            meta, _ = split(skill.read_text())
            assert set(meta) == fields and meta.get("disable-model-invocation", True) is True, skill
            policy = skill.parent / POLICY
            assert policy.exists() == (flagged and provider == "codex"), policy
            if policy.exists():
                assert yaml.safe_load(policy.read_text()) == {
                    "policy": {"allow_implicit_invocation": False}
                }
    assert {"tdd", "how"} <= explicit and "setup-pstack" not in explicit
    print(f"output: {len(explicit)} explicit-only skills")
    return explicit


def visible(home, name, provider="codex"):
    return home / PROVIDERS[provider][0] / f"pstack-{name}"


def check_publish(release, home):
    check_entries(home, release)
    publish(home, release)
    wanted = entries(home, release)
    assert all(
        owned(path) and path.read_bytes() == origin.read_bytes() for path, origin in wanted.items()
    )
    before = {path: path.stat().st_ino for path in wanted}
    publish(home, release)
    assert before == {path: path.stat().st_ino for path in wanted}
    assert {path for path in home.rglob("*") if path.is_file()} == set(wanted)


def check_cleanup(release, home, tmp):
    newer = tmp / "newer"
    shutil.copytree(release, newer)
    for name in ("tdd", "why"):
        shutil.rmtree(newer / "codex/skills" / name / "agents")
    for provider in PROVIDERS:
        for name in ("how", "recall"):
            shutil.rmtree(newer / provider / "skills" / name)
    personal = [
        visible(home, "setup-pstack") / POLICY,
        visible(home, "why") / "agents/notes.md",
        visible(home, "mine") / POLICY,
    ]
    for path in personal:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("personal")
    outside = tmp / "outside"
    outside.mkdir()
    (outside / "openai.yaml").write_text(f"# {MARK}\n")
    shutil.rmtree(visible(home, "recall") / "agents")
    (visible(home, "recall") / "agents").symlink_to(outside)
    check_entries(home, newer)
    publish(home, newer)
    assert (visible(home, "tdd") / "SKILL.md").is_file()
    assert not (visible(home, "tdd") / "agents").exists()
    assert not (visible(home, "why") / POLICY).exists()
    assert not any(visible(home, "how").iterdir())
    assert all(path.read_text() == "personal" for path in personal)
    assert (outside / "openai.yaml").read_text() == f"# {MARK}\n"


def check_conflicts(release, tmp):
    outside = tmp / "elsewhere"
    outside.mkdir()
    target = outside / "openai.yaml"

    def personal_file(skill):
        (skill / "agents").mkdir(parents=True)
        (skill / POLICY).write_bytes(b"personal \xff")

    def linked_file(skill):
        (skill / "agents").mkdir(parents=True)
        (skill / POLICY).symlink_to(target)

    def dangling_link(skill):
        (skill / "agents").mkdir(parents=True)
        (skill / POLICY).symlink_to(tmp / "nowhere")

    def linked_agents(skill):
        skill.mkdir(parents=True)
        (skill / "agents").symlink_to(outside)

    def linked_skill(skill):
        skill.parent.mkdir(parents=True)
        skill.symlink_to(outside)

    def agents_is_a_file(skill):
        skill.mkdir(parents=True)
        (skill / "agents").write_text("personal")

    def policy_is_a_folder(skill):
        (skill / POLICY).mkdir(parents=True)

    conflicts = (
        personal_file,
        linked_file,
        dangling_link,
        linked_agents,
        linked_skill,
        agents_is_a_file,
        policy_is_a_folder,
    )
    for conflict in conflicts:
        home = tmp / conflict.__name__
        conflict(visible(home, "tdd"))
        target.write_text(f"# {MARK}\n")
        before = sorted(home.rglob("*"))
        rejects("Refusing to overwrite", check_entries, home, release)
        assert before == sorted(home.rglob("*"))
        rejects("Refusing to overwrite", publish, home, release)
        assert [path.name for path in outside.iterdir()] == ["openai.yaml"]
        assert target.read_text() == f"# {MARK}\n"
        assert not (tmp / "nowhere").exists()
    assert (visible(tmp / "personal_file", "tdd") / POLICY).read_bytes() == b"personal \xff"
    print(f"publishing: {len(conflicts)} conflicts refused")


def check_codex(home, explicit):
    if not shutil.which("codex"):
        print("codex: not on PATH, skipped")
        return
    saved = dict(os.environ)
    os.environ.update(HOME=str(home), CODEX_HOME=str(home / ".codex"))
    try:
        listed = [name for name in inventory("codex", home, False) if name.startswith("pstack-")]
        prompt = run("codex", "debug", "prompt-input", "hello", cwd=home)
    finally:
        os.environ.clear()
        os.environ.update(saved)
    names = {path.parent.name for path in (home / ".codex/skills").glob("pstack-*/SKILL.md")}
    assert sorted(listed) == sorted(names), "Codex does not list every skill exactly once"
    offered = {name for name in names if f"- {name}: " in prompt}
    assert offered == names - {f"pstack-{name}" for name in explicit}, offered
    print(f"codex: lists {len(listed)} skills, offers the model {len(offered)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    checkout = Path(sys.argv[1]).resolve()
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        source = tmp / "source"
        for plugin in ("pstack", "cursor-team-kit"):
            shutil.copytree(checkout / plugin, source / plugin)
        check_validation(source, tmp)
        release = tmp / "release"
        for provider in PROVIDERS:
            compile_tree(
                source,
                release / provider,
                provider,
                str(release / provider),
                repairs=approved()["repairs"],
            )
        explicit = check_output_and_get_explicit_skills(source, release)
        home = tmp / "home"
        check_publish(release, home)
        check_codex(home, explicit)
        check_cleanup(release, home, tmp)
        check_conflicts(release, tmp)
