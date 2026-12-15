"""Compile one self-contained tree per provider from a cursor/plugins checkout."""

import json
import re
import shutil
from pathlib import Path

import yaml

from adapt import TRACE, adapt, residue

HERE = Path(__file__).resolve().parent
PROVIDERS = {
    "codex": (".codex/skills", "exec_command, apply_patch, update_plan, spawn_agent"),
    "claude": (".claude/skills", "Bash, Read, Edit, Write, Agent, AskUserQuestion"),
    "opencode": (
        ".config/opencode/skills",
        "bash, read, edit, write, task, question, todowrite",
    ),
}
KIT = {"deslop", "control-ui", "control-cli"}
MARK = "<!-- pstack-t3 managed -->"
NOTICE = "LICENSE.pstack-t3"
POLICY = "agents/openai.yaml"
EXPLICIT_ONLY = f"# {MARK}\npolicy:\n  allow_implicit_invocation: false\n"
REVIEWED_SKILL_FIELDS = {
    "name": str,
    "description": str,
    "disable-model-invocation": bool,
    "paths": list,
    "icon": str,
    "color": str,
}
REVIEWED_AGENT_FIELDS = {"name": str, "description": str, "is_background": bool, "model": str}


def split(text):
    match = re.fullmatch(r"---\n(.*?\n)---\n(.*)", text, re.S)
    if not match:
        raise ValueError("missing or unterminated frontmatter")
    header, body = match.groups()
    try:
        node = yaml.compose(header, yaml.SafeLoader)
        meta = yaml.safe_load(header)
    except yaml.YAMLError as err:
        raise ValueError(f"invalid frontmatter: {err}") from err
    if not isinstance(meta, dict):
        raise ValueError("frontmatter is not a mapping")
    seen = set()
    for key, _ in node.value:
        # Rejecting other tags also rejects "<<", which could hide a duplicate.
        if key.tag != "tag:yaml.org,2002:str":
            raise ValueError(f"frontmatter key {key.value!r} is not a string")
        if key.value in seen:
            raise ValueError(f"duplicate frontmatter field {key.value!r}")
        seen.add(key.value)
    return meta, body.lstrip()


def metadata(rel, text, fields):
    try:
        meta, body = split(text)
    except ValueError as err:
        raise ValueError(f"{rel}: {err}") from err
    if unknown := sorted(meta.keys() - fields.keys()):
        raise ValueError(f"{rel}: review unknown frontmatter fields {unknown}")
    for field in ("name", "description"):
        if not meta.get(field):
            raise ValueError(f"{rel}: missing frontmatter field {field!r}")
    for field, value in meta.items():
        kind = fields[field]
        if type(value) is not kind or (kind is list and any(type(item) is not str for item in value)):
            raise ValueError(f"{rel}: frontmatter field {field!r} has unexpected value {value!r}")
    return meta, body


def check(tree, root):
    for path in tree.rglob("*.md"):
        body = path.read_text()
        if matches := residue(body):
            raise ValueError(f"{path}: unmapped instruction {matches[0]}")
        for name in re.findall(r"\*\*([a-z-]+)\*\* skill", body):
            if not (tree / "skills" / name / "SKILL.md").is_file():
                raise ValueError(f"{path}: missing dependency {name}")
        for ref in re.findall(r"\]\(([^\s)#]+)", body):
            if ref.startswith(root + "/"):
                ref = ref[len(root) + 1 :]
                if not (tree / ref).exists():
                    raise ValueError(f"{path}: missing bundled file {ref}")
                continue
            if (
                ":" not in ref
                and not ref.startswith(("/", "<", "@", "~"))
                and not (path.parent / ref).exists()
            ):
                raise ValueError(f"{path}: broken reference {ref}")


def compile_tree(source, tree, provider, root, windows="", *, repairs=None, trace=None):
    skills = tree / "skills"
    for folder in ("skills", "agents"):
        shutil.copytree(
            source / "pstack" / folder,
            tree / folder,
            ignore=shutil.ignore_patterns("node_modules", "test", ".DS_Store"),
        )
    for name in KIT:
        shutil.copytree(source / "cursor-team-kit/skills" / name, skills / name)
    (skills / "create-skill").mkdir()
    shutil.copyfile(HERE / "create-skill.md", skills / "create-skill/SKILL.md")
    shutil.copyfile(HERE / "LICENSE", tree / "LICENSE")
    for plugin in ("pstack", "cursor-team-kit"):
        shutil.copyfile(source / plugin / "LICENSE", tree / f"LICENSE.{plugin}")
    names = {p.parent.name for p in skills.glob("*/SKILL.md")}
    command = re.compile(r"(?<![\w./:-])/(" + "|".join(sorted(names)) + r")(?![\w/-])")
    directory, tools = PROVIDERS[provider]
    intro = (
        f"{MARK}\nT3 Code ({provider}). Use available native tools ({tools}). Follow the session's "
        "orchestration and permission rules. Resolve bundled skills by reading "
        f"`{root}/skills/<name>/SKILL.md` with the original unprefixed name. "
        f"Resolve this skill's relative files under `{root}/skills/NAME/`. "
        f"Use `~/{directory}/` for personal skills. {windows}"
    )
    explicit = set()
    for path in tree.rglob("*.md"):
        rel = path.relative_to(tree).as_posix()
        body = path.read_text()
        if repairs and rel in repairs:
            before, after = repairs[rel]
            if body.count(before) != 1:
                raise ValueError(f"Stale repair for {rel}")
            body = body.replace(before, after)
        front = ""
        if path.name == "SKILL.md":
            meta, body = metadata(rel, body, REVIEWED_SKILL_FIELDS)
            name = path.parent.name
            if meta["name"] != name or not re.fullmatch("[a-z0-9-]{1,57}", name):
                raise ValueError(f"Invalid skill name in {rel}")
            desc = command.sub(r"$pstack-\1", meta["description"])
            if name == "make-bot-ui":
                desc = (
                    "Create a UI for a scheduled T3 webhook task and keep its credentials on the server."
                )
            desc = desc.replace("Grok Bot", "T3 task").replace(
                "an always-applied rule", "a shared role file"
            )
            front = f"---\nname: pstack-{name}\ndescription: {json.dumps(desc, ensure_ascii=False)}\n"
            if meta.get("disable-model-invocation"):
                explicit.add(name)
                if provider == "claude":
                    front += "disable-model-invocation: true\n"
            front += "---\n\n" + intro.replace("NAME", name).strip() + "\n\n"
        elif rel.startswith("agents/"):
            _, body = metadata(rel, body, REVIEWED_AGENT_FIELDS)
        if rel == "skills/statechart/references/render.md":
            body = re.sub(
                r"Install the npm package [^.]+(?:\.\d+)*[^.]*\.",
                "Pele is preinstalled. Run Bun from the release directory above @ROOT@ and use render(text).svg.",
                body,
                count=1,
            )
        if windows and rel == "skills/statechart/SKILL.md":
            body = re.sub(
                r"On native Windows, run .*?later\.",
                "Use the Linux script under WSL with the preinstalled tools.",
                body,
            )
        token = TRACE.set(trace.setdefault(rel, []) if trace is not None else None)
        try:
            body = adapt(rel, body, provider)
        finally:
            TRACE.reset(token)
        body = re.sub(
            r"@ROOT@/((?:docs/|README)[^)\s`]+)",
            r"https://github.com/cursor/plugins/blob/main/pstack/\1",
            body,
        )
        body = body.replace("@ROOT@", root)
        body = command.sub(r"$pstack-\1", body)
        body = re.sub(
            r"\]\(\.\./\.\./((?:docs/|README)[^)]+)\)",
            r"](https://github.com/cursor/plugins/blob/main/pstack/\1)",
            body,
        )
        path.write_text(front + body)
    audit = skills / "poteto-mode/scripts/worktree-audit.sh"
    script = audit.read_text()
    script = script[: script.index("# Transcripts dir:")] + script[script.index("now=$(date +%s)") :]
    script = (
        script[: script.index("\t# Most recent chat")]
        + '\tlast="-"; recent=yes\n'
        + script[script.index('\tcase "$dirty"') :]
    )
    audit.write_text(script)
    check(tree, root)
    adapter = f"{MARK}\n\npstack-t3\n\n".encode() + (tree / "LICENSE").read_bytes()
    for name in names:
        notice = adapter
        if name != "create-skill":
            plugin = "cursor-team-kit" if name in KIT else "pstack"
            notice += f"\nAdapted from cursor/plugins/{plugin}\n\n".encode()
            notice += (tree / f"LICENSE.{plugin}").read_bytes()
        (skills / name / NOTICE).write_bytes(notice)
        policy = skills / name / POLICY
        if policy.exists():
            raise ValueError(f"Review upstream Codex metadata in skills/{name}/{POLICY}")
        if provider == "codex" and name in explicit:
            policy.parent.mkdir(exist_ok=True)
            policy.write_text(EXPLICIT_ONLY)
    return sorted(names)
