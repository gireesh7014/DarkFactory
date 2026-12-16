"""Fill BAND seat details offline. Never sends messages or modifies the source mandates."""

import hashlib
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
ROLES = ("coordinator", "implementer", "reviewer")
HEADERS = ("harness", "model", "effort", "provider")
# BAND accepts short handles and owner-qualified addresses. Keep punctuation
# following a mention (for example the period ending a sentence) outside it.
PART = r"[\w-](?:[\w.-]*\w)?"
MENTION = re.compile(rf"@({PART}(?:/{PART})?)")


def render(seats):
    """Validate every seat before generating any files."""
    if not isinstance(seats, dict) or set(seats) != set(ROLES):
        raise ValueError("Expected exactly coordinator, implementer and reviewer.")
    handles = set()
    for role, seat in seats.items():
        if not isinstance(seat, dict) or set(seat) != {"handle", *HEADERS}:
            raise ValueError(f"{role} must have the fields shown in seats.example.json.")
        for key, value in seat.items():
            if not isinstance(value, str) or not value.isprintable() or value != value.strip():
                raise ValueError(f"{role}.{key} must be a single trimmed string.")
            if key in ("harness", "model") and not value:
                raise ValueError(f"Fill in {role}.{key} from the actual seat.")
            if "<" in value or ">" in value or value.casefold() in {"tbd", "todo", "unknown"}:
                raise ValueError(f"Replace the placeholder in {role}.{key}.")
        handle = seat["handle"].casefold()
        if not MENTION.fullmatch(handle) or handle in handles:
            raise ValueError(f"Use a distinct @handle for {role}.")
        handles.add(handle)

    files = {}
    for role, seat in seats.items():
        name = f"{role}.md"
        template = (ROOT / "mandates" / name).read_text(encoding="utf-8")
        header, _, body = template.partition("\n\n")
        if header != "Harness:\nModel:" or not body.startswith(f"# {role.title()}\n"):
            raise ValueError(f"Unexpected template header or role in {name}.")
        if set(MENTION.findall(body)) != set(ROLES) - {role}:
            raise ValueError(f"Check the peer mentions in {name}.")
        # Replace in one pass, even if a configured handle matches another role.
        body = MENTION.sub(lambda match: seats[match[1]]["handle"], body)
        header = "\n".join(f"{key.title()}: {seat[key]}" for key in HEADERS if seat[key])
        files[name] = f"{header}\n\n{body}".encode("utf-8")
    return files


def prepare(root):
    settings = root / "seats.local.json"
    if not settings.is_file():
        raise ValueError("Copy seats.example.json to seats.local.json and fill in the seats.")
    files = render(json.loads(settings.read_text(encoding="utf-8-sig")))
    candidate = root / "candidate"
    if candidate.exists():
        raise ValueError("Archive the existing candidate directory before preparing another.")
    candidate.mkdir()
    output = candidate / "mandates"
    output.mkdir()
    for name, data in files.items():
        (output / name).write_bytes(data)
    for name, data in files.items():
        print(hashlib.sha256(data).hexdigest(), name)


if __name__ == "__main__":
    try:
        prepare(ROOT)
    except (OSError, ValueError) as error:
        sys.exit(f"Preparation failed. {error}")
