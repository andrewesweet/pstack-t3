"""Install a tested revision into user skill directories on Linux and Windows."""

import argparse
import fcntl
import json
import os
import re
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from build import HERE, MARK, NOTICE, POLICY, PROVIDERS, compile_tree
from integrity import verify_source, verify_tree, windows_note

LOCK = json.loads((HERE / "upstream.json").read_text())
TOOLS = ["git", "rg", "jq", "gh", "bash", "bun", "node", "mise", "ffmpeg"]
PUBLISH_ORDER = (POLICY, NOTICE, "SKILL.md")
BASE = Path(".local/share/pstack-t3")


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fetch(dest):
    commit = LOCK["plugins"]
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Invalid plugins revision")
    run("git", "init", "-q", dest)
    run(
        "git",
        "fetch",
        "-q",
        "--depth=1",
        "https://github.com/cursor/plugins.git",
        commit,
        cwd=dest,
    )
    run("git", "checkout", "-q", "--detach", commit, cwd=dest)


def check_license(name, root, manifest):
    metadata = json.loads((root / manifest).read_text())
    if metadata.get("name") != name or metadata.get("license") != "MIT":
        raise ValueError(f"Review the licence declaration in {root / manifest}")
    approved = HERE / "LICENSES" / f"{name}.txt"
    if (root / "LICENSE").read_bytes() != approved.read_bytes():
        raise ValueError(f"Review changed licence or attribution for {name}")
    for path in root.rglob("*"):
        if path == root / "LICENSE" or "node_modules" in path.relative_to(root).parts:
            continue
        if re.fullmatch(
            r"(licen[cs]e|notice|copying|copyright|attribution)s?([._-].*)?", path.name, re.I
        ):
            raise ValueError(f"Review additional notice {path}")


def check_package(modules, name):
    package = modules / name
    if set(modules.rglob("package.json")) != {package / "package.json"}:
        raise ValueError(f"Review production dependencies in {modules}")
    check_license(name, package, "package.json")


def check_source(dest):
    if any(p.is_symlink() for d in ("pstack", "cursor-team-kit") for p in (dest / d).rglob("*")):
        raise ValueError("Unexpected upstream symlink")
    for plugin in ("pstack", "cursor-team-kit"):
        check_license(plugin, dest / plugin, ".cursor-plugin/plugin.json")


def dependencies(source, stage):
    for name in ("package.json", "bun.lock"):
        shutil.copyfile(HERE / name, stage / name)
    render = (source / "pstack/skills/statechart/references/render.md").read_text()
    version = json.loads((stage / "package.json").read_text())["dependencies"]["pele"]
    if f"pele@{version}" not in render:
        raise ValueError("Update the Pele dependency and lockfile")
    run(
        "bun",
        "install",
        "--production",
        "--frozen-lockfile",
        "--ignore-scripts",
        cwd=stage,
    )
    check_package(stage / "node_modules", "pele")
    script = (source / "pstack/skills/statechart/scripts/run.ts").read_text()
    specs = [re.search(rf'const {tool}_TOOL =\s*"([^"]+)"', script)[1] for tool in ("JAVA", "TLC")]
    if not re.fullmatch(r"java@temurin-\d+", specs[0]) or not re.fullmatch(
        r"http:tla2tools\[url=https://github.com/tlaplus/tlaplus/releases/download/v[\d.]+/tla2tools.jar,checksum=sha256:[0-9a-f]{64}\]@[\d.]+",
        specs[1],
    ):
        raise ValueError("Unrecognized statechart toolchain")
    for spec in specs:
        if subprocess.run(
            ["mise", "where", spec], cwd=stage, capture_output=True, check=False
        ).returncode:
            run("mise", "install", spec, cwd=stage)
    return specs


def watch_dependencies(tree):
    scripts = tree / "skills/poteto-mode/scripts"
    run(
        "bun",
        "install",
        "--production",
        "--frozen-lockfile",
        "--ignore-scripts",
        cwd=scripts,
    )
    check_package(scripts / "node_modules", "commander")
    key = sha256((scripts / "package.json").read_bytes() + b"\0" + (scripts / "bun.lock").read_bytes())
    (scripts / "node_modules/.poteto-mode-tools-install-key").write_text(key.hexdigest())


def entry_to_skill_folder(path):
    parts = [path, *path.parents]
    return parts[: 1 + next(i for i, part in enumerate(parts) if part.name.startswith("pstack-"))]


def owned(path):
    return (
        not any(part.is_symlink() for part in entry_to_skill_folder(path))
        and path.is_file()
        and MARK.encode() in path.read_bytes()
    )


def entries(home, release):
    return {
        home / directory / ("pstack-" + skill.parent.name) / filename: skill.parent / filename
        for provider, (directory, _) in PROVIDERS.items()
        for skill in (release / provider / "skills").glob("*/SKILL.md")
        for filename in PUBLISH_ORDER
        if filename != POLICY or (skill.parent / POLICY).is_file()
    }


def check_entry(path):
    folders = entry_to_skill_folder(path)[1:]
    if (
        path.is_symlink()
        or any(folder.is_symlink() or (folder.exists() and not folder.is_dir()) for folder in folders)
        or (path.exists() and not owned(path))
    ):
        raise ValueError(f"Refusing to overwrite {path}")


def check_entries(home, release):
    for path in entries(home, release):
        check_entry(path)


def publish(home, release):
    wanted = entries(home, release)
    for path, skill in wanted.items():
        check_entry(path)
        if path.exists() and path.read_bytes() == skill.read_bytes():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as temp:
            tmp = Path(temp) / "entry"
            shutil.copyfile(skill, tmp)
            tmp.replace(path)
    for directory, _ in PROVIDERS.values():
        for filename in reversed(PUBLISH_ORDER):
            for path in (home / directory).glob(f"pstack-*/{filename}"):
                if path not in wanted and owned(path):
                    path.unlink()
                    if filename == POLICY and not any(path.parent.iterdir()):
                        path.parent.rmdir()


def verify(home, state):
    release = home / BASE / state["release"]
    for name, expected in state["files"].items():
        if digest(release / name) != expected:
            raise ValueError(f"Changed {release / name}")
    visible = entries(home, release)
    if not visible or len(visible) != state["entries"]:
        raise ValueError("Incomplete provider trees")
    for path, skill in visible.items():
        if not owned(path) or digest(path) != digest(skill):
            raise ValueError(f"Missing or changed {path}")


def deploy(home, windows, source=None, check=False):
    missing = [name for name in TOOLS if not shutil.which(name)]
    if missing:
        raise ValueError(f"Missing prerequisites: {missing}")
    homes = [home] + ([windows] if windows else [])
    version = sha256(
        b"".join(
            (HERE / f).read_bytes()
            for f in (
                "build.py",
                "adapt.py",
                "integrity.py",
                "release.json",
                "install.py",
                "upstream.json",
                "create-skill.md",
                "package.json",
                "bun.lock",
                "LICENSE",
                *sorted((HERE / "LICENSES").glob("*.txt")),
            )
        )
    ).hexdigest()
    marker = home / BASE / "installed.json"
    try:
        installed = json.loads(marker.read_text())
        if installed["version"] != version or list(installed["homes"]) != list(map(str, homes)):
            raise ValueError("Update available")
        for target in homes:
            verify(target, installed["homes"][str(target)])
        for spec in installed["mise"]:
            run("mise", "where", spec)
        print("Verified", LOCK, installed["release"])
        return
    except (FileNotFoundError, ValueError, subprocess.CalledProcessError):
        if check:
            raise
    release = version[:12] + "-" + os.urandom(4).hex()
    installed = {"version": version, "release": release, "upstream": LOCK, "homes": {}}
    with TemporaryDirectory(dir=marker.parent) as temp:
        if source is None:
            source = Path(temp) / "plugins"
            fetch(source)
        if run("git", "rev-parse", "HEAD", cwd=source) != LOCK["plugins"]:
            raise ValueError("Unexpected upstream revision")
        check_source(source)
        manifest = verify_source(source, LOCK)
        for target in homes:
            folder = target / BASE / release
            folder.parent.mkdir(parents=True, exist_ok=True)
            native = target == home
            with TemporaryDirectory(dir=folder.parent) as staging:
                stage = Path(staging)
                if native:
                    installed["mise"] = dependencies(source, stage)
                for provider in PROVIDERS:
                    root = str(folder / provider)
                    note = ""
                    if not native:
                        root = run("wslpath", "-m", root)
                        linux = home / BASE / release / provider
                        note = windows_note(linux)
                    compile_tree(
                        source, stage / provider, provider, root, note, repairs=manifest["repairs"]
                    )
                    verify_tree(manifest, stage / provider, provider, root, "" if native else str(linux))
                    if native:
                        watch_dependencies(stage / provider)
                check_entries(target, stage)
                files = {
                    p.relative_to(stage).as_posix(): digest(p) for p in stage.rglob("*") if p.is_file()
                }
                installed["homes"][str(target)] = {
                    "release": release,
                    "files": files,
                    "entries": len(entries(target, stage)),
                }
                stage.rename(folder)
        for target in homes:
            publish(target, target / BASE / release)
            verify(target, installed["homes"][str(target)])
        temp_marker = marker.with_suffix(".new")
        temp_marker.write_text(json.dumps(installed, indent=2) + "\n")
        temp_marker.replace(marker)
        print("Installed", LOCK, release)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-home", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    base = Path.home() / BASE
    if not args.check:
        base.mkdir(parents=True, exist_ok=True)
    with (base / "lock").open("r" if args.check else "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        deploy(Path.home(), args.windows_home, check=args.check)
