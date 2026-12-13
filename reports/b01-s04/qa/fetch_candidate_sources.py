"""Check out candidate source pins into a fresh sibling-repository directory."""
import argparse
import json
import re
import subprocess
from pathlib import Path


def git(repository, *args):
    return subprocess.check_output(["git", "-C", str(repository), *args], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    pins = json.loads(Path(__file__).with_name("component-pins.json").read_text())
    args.destination.mkdir()
    initial = {}
    for item in pins["components"].values():
        repository = args.destination / item["repository"]
        revision = item["candidate"]
        branch = item["remote_branch"]
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError(f"Invalid commit for {repository.name}")
        if not repository.exists():
            repository.mkdir()
            git(repository, "init", "--quiet")
            git(repository, "remote", "add", "origin", item["remote_url"])
            initial[repository] = revision
        git(repository, "fetch", "--no-tags", "origin", f"refs/heads/{branch}")
        git(repository, "merge-base", "--is-ancestor", revision, "FETCH_HEAD")
        if initial[repository] == revision:
            git(repository, "checkout", "--quiet", "--detach", revision)
        print(f"{repository.name} {branch} {revision}", flush=True)


if __name__ == "__main__":
    main()
