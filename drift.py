import difflib
import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from build import PROVIDERS, compile_tree, split
from install import check_source
from integrity import fingerprint, inputs, tree_digest, windows_note
from scenarios import check_scenarios


@dataclass
class Snapshot:
    source: dict
    trees: dict
    documents: dict
    trace: dict

    def seal(self, lock, repairs):
        return dict(
            lock=lock,
            source=fingerprint(self.source),
            trees=self.trees,
            trace=fingerprint(self.trace),
            repairs=repairs,
        )


def snapshot(source, repairs, *, validate=True):
    check_source(source)
    index = inputs(source)
    trees, documents, trace = {}, {}, {}
    with TemporaryDirectory() as tmp:
        for platform in ("linux", "windows"):
            for provider in PROVIDERS:
                key = f"{platform}/{provider}"
                tree = Path(tmp) / key
                linux = "/wsl/release/" + provider if platform == "windows" else ""
                note = windows_note(linux) if linux else ""
                root = ("C:/release/" if linux else "/opt/release/") + provider
                events = {}
                compile_tree(source, tree, provider, root, note, repairs=repairs, trace=events)
                if validate:
                    check_scenarios(tree, provider)
                trees[key] = tree_digest(tree, root, linux)
                documents[key] = {
                    p.relative_to(tree).as_posix(): p.read_text() for p in tree.rglob("*.md")
                }
                trace[key] = events
    if repairs.keys() - documents["linux/codex"].keys():
        raise ValueError("Orphaned repair")
    return Snapshot(index, trees, documents, trace)


def changed(left, right):
    return sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))


def excerpt(old, new):
    return "\n".join(difflib.unified_diff(old.splitlines(), new.splitlines(), n=3, lineterm=""))


def edits_preserved(old, new, before, after):
    def changes(a, b):
        return Counter(a.splitlines()) - Counter(b.splitlines())

    return changes(old, new) == changes(before, after) and changes(new, old) == changes(after, before)


def single_line_anchor(old, new):
    def spelling(line):
        line = re.sub(r"(?<=\w) +(?=\w)", " ", line)
        line = re.sub(r"(?<=\w)’(?=\w)", "'", line)
        return re.sub(r", (?=(?:and|or) )", " ", line)

    left, right = old.splitlines(keepends=True), new.splitlines(keepends=True)
    if len(left) != len(right):
        return None
    edits = [(a, b) for a, b in zip(left, right, strict=True) if a != b]
    if len(edits) != 1:
        return None
    a, b = edits[0]
    if (
        len(a) > 1000
        or len(b) > 1000
        or new.count(b) != 1
        or old.count(a) != 1
        or spelling(a) != spelling(b)
    ):
        return None
    return [b, a]


def version_only(old, new):
    a, b = json.loads(old), json.loads(new)
    previous, current = a.pop("version", None), b.pop("version", None)
    return a == b and previous and re.fullmatch(r"\d+\.\d+\.\d+", current or "")


def source_delta(base, candidate, paths):
    prose, reasons = {}, set()
    for path in paths:
        a, b = base / path, candidate / path
        if not (a.is_file() and b.is_file()) or a.stat().st_mode & 0o111 != b.stat().st_mode & 0o111:
            reasons.add("inventory")
            continue
        if path in {
            "pstack/plugin.json",
            "pstack/.cursor-plugin/plugin.json",
            "cursor-team-kit/.cursor-plugin/plugin.json",
        } and version_only(a.read_text(), b.read_text()):
            continue
        if not path.endswith(".md") or "/test/" in path:
            reasons.add("non-prose")
            continue
        old, new = a.read_text(), b.read_text()
        rel = path.split("/", 1)[1]
        if rel.endswith("/SKILL.md") or rel.startswith("agents/"):
            if split(old)[0] != split(new)[0]:
                reasons.add("metadata")
        tokens = r"`[^`\n]+`|https?://[^\s)]+|\b[A-Z][a-z]+[A-Z]\w+"
        if re.findall(tokens, old) != re.findall(tokens, new):
            reasons.add("tool-or-link")
        if len(old) + len(new) > 60000:
            reasons.add("oversize")
        prose[rel] = (old, new)
    return prose, reasons


def hits(snapshot, key, path):
    return [(rule, digest) for rule, _, _, digest in snapshot.trace[key][path]]


@dataclass
class Decision:
    status: str
    reasons: list
    paths: list
    seal: dict
    evidence: dict

    def receipt(self, adapter):
        return fingerprint([adapter, self.status, self.seal, self.evidence])


def compare(base, candidate, published, lock):
    current = snapshot(base, published["repairs"])
    if current.seal(published["lock"], published["repairs"]) != published:
        raise ValueError("Published baseline does not reproduce")
    check_source(candidate)
    paths = changed(current.source, inputs(candidate))
    if not paths and lock["t3"] == published["lock"]["t3"]:
        return Decision("skip", [], [], published, {})
    edits, reasons = source_delta(base, candidate, paths)
    if len(edits) > 5:
        reasons.add("review-budget")
    if reasons:
        return Decision("hold", sorted(reasons), paths, {}, {})
    repairs = published["repairs"].copy()
    uncorrected = snapshot(candidate, repairs, validate=False)
    for path, (old, new) in edits.items():
        if any(path not in d for d in uncorrected.documents.values()):
            reasons.add("untracked-text")
            continue
        if any(hits(current, key, path) != hits(uncorrected, key, path) for key in current.trees):
            anchor = single_line_anchor(old, new)
            if anchor and path not in repairs:
                repairs[path] = anchor
            else:
                reasons.add("translated-span")
        elif any(
            current.documents[key][path] == uncorrected.documents[key][path] for key in current.trees
        ):
            reasons.add("discarded-change")
    if reasons:
        return Decision("hold", sorted(reasons), paths, {}, {})
    proposed = snapshot(candidate, repairs)
    evidence = {}
    for path, (old, new) in edits.items():
        outputs = {}
        for key in current.trees:
            before, after = current.documents[key][path], proposed.documents[key][path]
            if path in repairs and before != after:
                reasons.add("repair-changed-output")
            if path not in repairs and not edits_preserved(old, new, before, after):
                reasons.add("partial-translation")
            if hits(current, key, path) != hits(proposed, key, path):
                reasons.add("rule-coverage")
            delta = excerpt(before, after)
            if not delta:
                delta = after
            outputs.setdefault(delta, []).append(key)
        evidence[path] = dict(source=excerpt(old, new), outputs=list(outputs.items()))
    for key in current.trees:
        if set(changed(current.documents[key], proposed.documents[key])) - edits.keys():
            reasons.add("unexpected-output")
    if reasons:
        return Decision("hold", sorted(reasons), paths, {}, {})
    status = "review" if edits else "automatic"
    return Decision(status, [], paths, proposed.seal(lock, repairs), evidence)
