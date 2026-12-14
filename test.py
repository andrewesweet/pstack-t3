"""Exercise an install in a disposable profile, including a rejected update."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from install import BASE, LOCK, PROVIDERS, deploy, run

source = Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    home = Path(tmp)
    base = home / BASE
    base.mkdir(parents=True)
    original = home / ".agents/skills/tdd/SKILL.md"
    original.parent.mkdir(parents=True)
    original.write_text("personal")
    deploy(home, None, source)
    before = (base / "installed.json").read_bytes()
    deploy(home, None, source)
    assert before == (base / "installed.json").read_bytes()
    assert original.read_text() == "personal"
    release = base / json.loads(before)["release"]
    for provider, (directory, _) in PROVIDERS.items():
        root = release / provider
        for name in (
            "poteto-mode",
            "statechart",
            "tdd",
            "teach",
            "control-cli",
            "control-ui",
            "deslop",
            "create-skill",
        ):
            entry = home / directory / f"pstack-{name}/SKILL.md"
            assert f"name: pstack-{name}\n" in entry.read_text()
            assert str(root) in entry.read_text()
        assert "orchestrator_capabilities" in (root / "skills/poteto-mode/SKILL.md").read_text()
        assert "watch_pull_request" in (root / "skills/poteto-mode/playbooks/babysit.md").read_text()
        assert "Usage" in run(root / "skills/poteto-mode/scripts/watch-pr/watch-pr", "--help")
    corpus = source / "pstack/skills/statechart/scripts/test/corpus/CounterFan"
    chart = subprocess.run(
        [
            root / "skills/statechart/scripts/statechart",
            corpus / "CounterFan.tla",
            "--out",
            home / "charts",
        ],
        stdout=subprocess.PIPE,
        check=False,
        text=True,
    )
    assert chart.returncode == 1 and "NotDone breaks" in chart.stdout, chart.stdout
    assert list((home / "charts").glob("*.mmd"))
    run(
        "bun",
        "-e",
        'import {render} from "pele"; if(!render("graph TD; A-->B").svg.includes("<svg")) process.exit(1)',
        cwd=release,
    )
    rev = LOCK["plugins"]
    LOCK["plugins"] = "0" * 40
    entry.write_text("personal")
    try:
        deploy(home, None, source)
        raise AssertionError("Accepted an unexpected source revision")
    except ValueError as err:
        assert "revision" in str(err)
    assert before == (base / "installed.json").read_bytes()
    LOCK["plugins"] = rev
    try:
        deploy(home, None, source)
        raise AssertionError("Overwrote a personal skill")
    except ValueError as err:
        assert "overwrite" in str(err)
    assert entry.read_text() == "personal"
    entry.unlink()
    deploy(home, None, source)
    deploy(home, None, check=True)
