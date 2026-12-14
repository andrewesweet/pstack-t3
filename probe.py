"""Ask the same skill catalogs that T3 consumes, without starting model turns."""

import argparse
import json
import re
import subprocess
import time
from pathlib import Path


def exchange(cmd, requests, cwd):
    with subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        cwd=cwd,
    ) as proc:
        try:
            for msg in requests:
                proc.stdin.write(json.dumps(msg) + "\n")
                proc.stdin.flush()
                for line in proc.stdout:
                    response = json.loads(line)
                    if response.get("type") == "control_response" or response.get("id") == msg.get(
                        "id", -1
                    ):
                        break
                else:
                    raise RuntimeError(f"{cmd[0]} closed its output")
            return response
        finally:
            proc.terminate()


def launcher(home, name, windows):
    if not windows:
        return name
    if name == "opencode":
        settings = json.loads((home / ".t3/userdata/settings.json").read_text())
        binary = settings["providerInstances"]["opencode"]["config"]["binaryPath"]
        return subprocess.check_output(["wslpath", "-u", binary], text=True).strip()
    cmd = (home / f"bin/{name}.cmd").read_text()
    return home / re.search(r'AppData[^"]+?\.exe', cmd)[0].replace("\\", "/")


def inventory(provider, home, windows):
    binary = launcher(home, provider, windows)
    if provider == "codex":
        cwd = (
            subprocess.check_output(["wslpath", "-w", home], text=True).strip() if windows else str(home)
        )
        result = exchange(
            [binary, "app-server"],
            [
                {
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "clientInfo": {
                            "name": "probe",
                            "version": "1",
                            "title": "Probe",
                        },
                        "capabilities": {"experimentalApi": True},
                    },
                },
                {
                    "id": 2,
                    "method": "skills/list",
                    "params": {"cwds": [cwd], "forceReload": True},
                },
            ],
            home,
        )
        return [s["name"] for s in result["result"]["data"][0]["skills"] if s.get("enabled", True)]
    if provider == "claude":
        result = exchange(
            [
                binary,
                "-p",
                "--verbose",
                "--input-format",
                "stream-json",
                "--output-format",
                "stream-json",
                "--no-session-persistence",
            ],
            [
                {
                    "type": "control_request",
                    "request_id": "1",
                    "request": {"subtype": "initialize"},
                },
            ],
            home,
        )
        return [s["name"] for s in result["response"]["response"]["commands"]]
    for _ in range(12):
        response = subprocess.check_output([binary, "api", "get", "/api/skill"], cwd=home, timeout=40)
        data = json.loads(response)["data"]
        if any(s["id"] == "pstack-poteto-mode" for s in data):
            break
        time.sleep(1)
    for skill in data:
        if skill["id"].startswith("pstack-") and "T3 Code (opencode)" not in skill["content"]:
            raise RuntimeError(f"Wrong provider for {skill['path']}")
    return [s["id"] for s in data]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-home", type=Path)
    parser.add_argument("providers", nargs="*")
    args = parser.parse_args()
    home = args.windows_home or Path.home()
    state = json.loads((Path.home() / ".local/share/pstack-t3/installed.json").read_text())
    tree = home / ".local/share/pstack-t3" / state["release"] / "codex/skills"
    expected = {"pstack-" + p.parent.name for p in tree.glob("*/SKILL.md")}
    if not expected:
        raise SystemExit("Empty inventory")
    for name in args.providers or ["codex", "claude", "opencode"]:
        actual = inventory(name, home, bool(args.windows_home))
        missing = sorted(k for k in expected if actual.count(k) != 1)
        old = sorted(set(actual).intersection({"poteto-mode", "pstack:poteto-mode"}))
        print(
            name,
            len(expected),
            "expected, missing or duplicated",
            missing,
            "legacy",
            old,
            flush=True,
        )
        if missing or old:
            raise SystemExit(1)
