import argparse
import json
import os
import re
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from build import HERE
from drift import compare, snapshot
from install import LOCK, check_source, run
from integrity import approved, fingerprint, inputs

UPSTREAM = "https://github.com/cursor/plugins.git"
REPO = "andrewesweet/pstack-t3"
TICKET_LIFETIME = 7200


def revision(value):
    if not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError("Invalid revision")
    return value


def checkout(path, sha):
    run("git", "init", "-q", path)
    run("git", "fetch", "-q", "--depth=1", UPSTREAM, revision(sha), cwd=path)
    run("git", "checkout", "-q", "--detach", sha, cwd=path)


def write(name, data):
    (HERE / name).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def output(**values):
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as stream:
            for key, value in values.items():
                if not re.fullmatch("[a-zA-Z0-9_.-]+", value):
                    raise ValueError("Invalid workflow output")
                print(f"{key}={value}", file=stream)
    print(json.dumps(values))


def make_ticket(decision, adapter, issued):
    return f"{issued}.{fingerprint([issued, decision.receipt(adapter)])}"


def ticket_valid(decision, adapter, actor, ticket):
    timestamp = ticket.partition(".")[0]
    if not re.fullmatch("[0-9]{10}", timestamp):
        return False
    issued = int(timestamp)
    return (
        decision.status == "review"
        and actor == REPO.split("/")[0]
        and 0 <= time.time() - issued <= TICKET_LIFETIME
        and ticket == make_ticket(decision, adapter, issued)
    )


def prepare(source, target, t3, scan, ticket):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", t3):
        raise ValueError("Invalid T3 release")
    checkout(source, target)
    published = approved()
    if not scan:
        manifest = snapshot(source, published["repairs"]).seal(LOCK, published["repairs"])
        if manifest != published or target != LOCK["plugins"] or t3 != LOCK["t3"]:
            raise ValueError("Pinned build does not match reviewed manifest")
    else:
        adapter = run("git", "rev-parse", "HEAD", cwd=HERE)
        try:
            check_source(source)
        except (OSError, ValueError):
            trees = run("git", "ls-tree", "HEAD", "pstack", "cursor-team-kit", cwd=source)
            output(key=fingerprint([adapter, trees, t3]))
            raise
        output(key=fingerprint([adapter, fingerprint(inputs(source)), t3]))
        if adapter != run("git", "rev-parse", "origin/stable", cwd=HERE):
            raise ValueError("Release the adapter on its pinned inputs first")
        if published["lock"] != LOCK:
            raise ValueError("Stale baseline")
        with TemporaryDirectory() as tmp:
            base = Path(tmp) / "published"
            checkout(base, LOCK["plugins"])
            decision = compare(base, source, published, {"plugins": target, "t3": t3})
        print(json.dumps({"paths": decision.paths, "reasons": decision.reasons}))
        if decision.status == "skip":
            output(status="skip")
            return
        if decision.status != "automatic" and not ticket_valid(
            decision, adapter, os.environ.get("GITHUB_ACTOR"), ticket
        ):
            output(status="hold", reason=".".join(decision.reasons) or "review-required")
            return
        manifest = decision.seal
        write("release.json", manifest)
        write("upstream.json", manifest["lock"])
    output(status="ready", digest=fingerprint(manifest), target=target, t3=t3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["seal", "pinned", "scan"])
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    if args.mode == "seal":
        if run("git", "rev-parse", "HEAD", cwd=args.source) != LOCK["plugins"]:
            raise ValueError("Check out the pinned source first")
        repairs = approved()["repairs"]
        write("release.json", snapshot(args.source, repairs).seal(LOCK, repairs))
        return
    target, t3 = LOCK["plugins"], LOCK["t3"]
    if args.mode == "scan":
        target = os.environ.get("TARGET") or run("git", "ls-remote", UPSTREAM, "HEAD").split()[0]
        t3 = os.environ["T3"]
    output(candidate=revision(target))
    prepare(args.source, target, t3, args.mode == "scan", os.environ.get("TICKET", ""))


if __name__ == "__main__":
    main()
