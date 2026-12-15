"""Verify the supplied release, then make a private LF copy for WSL and Docker."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
SOURCE = ROOT.parent / "starfield-buildathon-2026"
KICKOFF = LOCAL / SOURCE.name
MANIFEST = "kickoff-manifest.json"
DIGEST = "f29e040673771a8e00a3f0c244050103b34fa7ae651629626b1e50373df7dde6"


def verify(source, *, normalize=False):
    def read(name, expected):
        file = source / name
        if file.is_symlink() or not file.resolve().is_relative_to(source.resolve()):
            raise ValueError(f"Unexpected path {name}")
        data = file.read_bytes()
        if normalize:
            data = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Release mismatch in {name}. Check the organizer release.")
        return data

    manifest = read(MANIFEST, DIGEST)
    files = {name: read(name, sha) for name, sha in json.loads(manifest).items()}
    return {MANIFEST: manifest, **files}


def main():
    files = verify(SOURCE, normalize=True)
    if KICKOFF.exists():
        verify(KICKOFF)
        extra = {p.relative_to(KICKOFF).as_posix() for p in KICKOFF.rglob("*")
                 if p.is_symlink() or (p.is_file() and ".pytest_cache" not in p.parts)} - files.keys()
        if extra:
            raise ValueError(f"Unexpected release files: {sorted(extra)}")
    else:
        KICKOFF.mkdir(parents=True)
        for name, data in files.items():
            path = KICKOFF / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        verify(KICKOFF)
    print(f"Verified {len(files)-1} files and manifest in {KICKOFF}")


if __name__ == "__main__":
    main()
