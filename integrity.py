import json
from hashlib import sha256

from build import HERE, KIT


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def inputs(source):
    roots = ["pstack/skills", "pstack/agents"] + [f"cursor-team-kit/skills/{name}" for name in KIT]
    paths = [f for root in roots for f in (source / root).rglob("*")]
    for plugin in ("pstack", "cursor-team-kit"):
        paths.extend(source / plugin / f for f in ("LICENSE", ".cursor-plugin/plugin.json"))
    paths.append(source / "pstack/plugin.json")
    index = {}
    for path in paths:
        if path.is_symlink():
            raise ValueError("Upstream symlink")
        if not path.is_dir():
            key = path.relative_to(source).as_posix()
            index[key] = [bool(path.stat().st_mode & 0o111), sha256(path.read_bytes()).hexdigest()]
    for path in (source / "pstack").iterdir():
        if path.is_dir():
            index[f"pstack/{path.name}/"] = None
    return index


def windows_note(linux):
    return (
        "On Windows run bundled scripts via wsl.exe -d Ubuntu-24.04 -- bash -lc "
        f"with script root {linux}. Convert Windows input paths with wslpath."
    )


def tree_digest(tree, root, linux=""):
    hashes = {}
    for file in tree.rglob("*"):
        if file.is_symlink():
            raise ValueError("Generated symlink")
        if not file.is_file():
            continue
        data = file.read_bytes()
        if file.suffix == ".md":
            data = data.replace(root.encode(), b"@ROOT@")
            if linux:
                data = data.replace(linux.encode(), b"@LINUX@")
        hashes[file.relative_to(tree).as_posix()] = sha256(data).hexdigest()
    return fingerprint(hashes)


def approved():
    return json.loads((HERE / "release.json").read_text())


def verify_source(source, lock):
    manifest = approved()
    if manifest["lock"] != lock or fingerprint(inputs(source)) != manifest["source"]:
        raise ValueError("Unreviewed source or lock")
    return manifest


def verify_tree(manifest, tree, provider, root, linux=""):
    key = ("windows/" if linux else "linux/") + provider
    if tree_digest(tree, root, linux) != manifest["trees"][key]:
        raise ValueError(f"Generated tree differs from review for {key}")
