import fcntl
import json
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from build import HERE
from drift import compare
from gate import REPO, TICKET_LIFETIME, UPSTREAM, checkout, make_ticket, revision
from install import LOCK, check_source, run
from integrity import approved, fingerprint, inputs
from review import ReviewHold, review

STATE = Path.home() / ".local/state/pstack-t3"
DAY = 86400
MAX_ATTEMPTS = 3


def save(path, data):
    stage = path.with_suffix(".tmp")
    stage.write_text(json.dumps(data, indent=2) + "\n")
    stage.replace(path)


def assess(base, candidate, lock, folder, adapter, now, judge=review):
    published = approved()
    key = fingerprint([adapter, fingerprint(inputs(candidate)), lock["t3"]])
    path = folder / f"{key}.json"
    state = json.loads(path.read_text()) if path.exists() else {"first": now}
    if state.get("status") == "hold":
        return "hold", None
    if state.get("status") == "sent" and now <= state.get("sent", 0) + TICKET_LIFETIME:
        return "sent", None
    if state.get("attempts", 0) >= MAX_ATTEMPTS:
        raise RuntimeError(f"Review attempts exhausted for {key}")
    decision = compare(base, candidate, published, lock)
    if decision.status != "review":
        return decision.status, None
    if now - state["first"] < DAY:
        save(path, state)
        return "cooling", None
    attempt = dict(
        first=state["first"], receipt=decision.receipt(adapter), attempts=state.get("attempts", 0) + 1
    )
    save(path, {**attempt, "status": "pending"})
    try:
        verdicts = judge(decision.evidence)
    except ReviewHold as exc:
        save(path, {**attempt, "status": "hold", "reason": str(exc)})
        return "hold", None
    save(path, {**attempt, "verdicts": verdicts})
    return "reviewed", (path, make_ticket(decision, adapter, int(time.time())))


def main():
    adapter = revision(run("git", "rev-parse", "HEAD", cwd=HERE))
    remote = run("git", "ls-remote", f"https://github.com/{REPO}.git", "refs/heads/stable").split()[0]
    if adapter != remote or run("git", "status", "--porcelain", cwd=HERE):
        raise ValueError("Use a clean, current stable checkout")
    head = revision(run("git", "ls-remote", UPSTREAM, "HEAD").split()[0])
    t3 = run("gh", "api", "repos/pingdotgg/t3code/releases/latest", "--jq", ".tag_name")
    lock = {"plugins": head, "t3": t3}
    with TemporaryDirectory() as tmp:
        base, candidate = Path(tmp) / "base", Path(tmp) / "candidate"
        checkout(candidate, head)
        check_source(candidate)
        if fingerprint(inputs(candidate)) == approved()["source"]:
            print("No bundled edits")
            return
        checkout(base, LOCK["plugins"])
        status, result = assess(base, candidate, lock, STATE, adapter, time.time())
    print(status, head)
    if result:
        path, ticket = result
        run(
            "gh",
            "workflow",
            "run",
            "update.yml",
            "--repo",
            REPO,
            "--ref",
            "main",
            "-f",
            f"target={head}",
            "-f",
            f"ticket={ticket}",
        )
        state = json.loads(path.read_text())
        save(path, {**state, "status": "sent", "sent": time.time()})


if __name__ == "__main__":
    os.umask(0o077)
    STATE.mkdir(exist_ok=True, parents=True)
    with (HERE.parent / "sync.lock").open("a") as fd:
        fcntl.flock(fd, fcntl.LOCK_SH)
        with (STATE / "lock").open("a") as job:
            fcntl.flock(job, fcntl.LOCK_EX | fcntl.LOCK_NB)
            main()
