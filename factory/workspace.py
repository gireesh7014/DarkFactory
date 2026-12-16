"""Build an isolated, reproducible Toy workspace using the team's existing scripts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "infrastructure"
sys.path.insert(0, str(SOURCE))
import bootstrap

WORK = ROOT / ".practice"
INFRA = WORK / "infrastructure"
REPO = INFRA / ".local/band-work/toy-result"
SCRIPTS = (
    "bootstrap.py", "setup.sh", "browser-libs.sh", "env.sh", "bin/docker",
    "review.py", "toy.sh", "practice.py", "room_audit.py", "usage.py",
    "stress.py", "benchmark.py", "test_infrastructure.py",
)


def write_once(path, data):
    if path.is_file() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def main():
    # The release digest check only compares bytes. No stage content is displayed.
    release = bootstrap.verify(bootstrap.SOURCE, normalize=True)
    for name, data in release.items():
        write_once(WORK / bootstrap.SOURCE.name / name, data)
    hashes = {}
    for name in SCRIPTS:
        data = (SOURCE / name).read_bytes().replace(b"\r\n", b"\n")
        write_once(INFRA / name, data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    write_once(WORK / "scripts.json", json.dumps(hashes, indent=2).encode())
    subprocess.run([sys.executable, "-B", "bootstrap.py"], cwd=INFRA, check=True)

    # No scaffold or untracked instruction files. The first commit belongs to the seat.
    if not REPO.exists():
        REPO.mkdir(parents=True)
        subprocess.run(["git", "init", "-b", "main", str(REPO)], check=True)
        for key, val in (("core.autocrlf", "false"), ("core.filemode", "false"),
                         ("user.name", "Implementer"), ("user.email", "implementer@example.test")):
            subprocess.run(["git", "-C", str(REPO), "config", "--local", key, val], check=True)
    if not (REPO / ".git").is_dir():
        raise SystemExit("Unexpected Toy checkout. Preserve it and use a fresh workspace.")
    (REPO.parent / "checks").mkdir(exist_ok=True)
    print("Toy checkout:", REPO)
    subprocess.run(["git", "-C", str(REPO), "status", "--short", "--branch"], check=True)


if __name__ == "__main__":
    main()
