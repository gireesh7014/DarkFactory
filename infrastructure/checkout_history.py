"""Keep the history of a newly provisioned, isolated result repository append-only."""
from pathlib import Path
import subprocess


# This hook lives only in the private Git metadata of the local work repository.
# It runs during a reference transaction, including for commit --amend --no-verify.
GUARD = b"""#!/bin/sh
set -eu
test "$1" = prepared || exit 0
while read -r old new ref; do
    case "$ref" in
        refs/heads/main) ;;
        *) continue ;;
    esac
    if test -f "$(git rev-parse --git-path df-review)"; then
        echo 'Revision frozen for review. Check BAND and band_packet.py STATE before making any changes.' >&2
        exit 1
    fi
    current=$(git rev-parse --verify -q "$ref" || :)
    test -n "$current" || continue
    if ! git merge-base --is-ancestor "$current" "$new" 2>/dev/null; then
        echo 'The result history is append-only. Preserve the existing commit. A permitted repair needs a new commit.' >&2
        exit 1
    fi
done
"""


def hook_path(repo):
    return Path(repo)/".git"/"hooks"/"reference-transaction"


def verify(repo):
    path=hook_path(repo)
    if path.is_symlink() or not path.is_file() or path.read_bytes()!=GUARD:
        raise ValueError("Result history safeguard missing or changed")
    hooks=subprocess.check_output(["git","-C",repo,"rev-parse","--git-path","hooks"],
                                  text=True).strip()
    if (Path(repo)/hooks).resolve()!=path.parent.resolve():
        raise ValueError("Git uses a different hooks directory")


def install(repo):
    repo=Path(repo)
    if (repo.is_symlink() or (repo/".git").is_symlink() or
            not (repo/".git").is_dir() or hook_path(repo).parent.is_symlink()):
        raise ValueError("Expected a dedicated local result repository")
    if subprocess.check_output(["git","-C",repo,"rev-list","--all","--max-count=1"]).strip():
        raise ValueError("History guard requires a fresh repository")
    path=hook_path(repo)
    path.parent.mkdir(exist_ok=True)
    with path.open("xb") as out:
        out.write(GUARD)
    path.chmod(0o755)
    verify(repo)
