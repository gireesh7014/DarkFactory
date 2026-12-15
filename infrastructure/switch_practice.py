"""Change only the existing three-seat Toy room. Preserve original mandate bodies."""
import argparse
from datetime import datetime, timezone
import json
import re
import subprocess
import sys

from bootstrap import LOCAL, KICKOFF, verify
from practice import REPO, ROLES, participants, run
from usage import remember_sessions

NEMOTRON = "openrouter/nvidia/nemotron-3.5-super-vl:free"
GEMMA = "google/gemma-4-31b-it"
FLASH = "google/gemini-3.5-flash-lite"
ROUTES = (NEMOTRON, GEMMA, FLASH, "google/gemini-3.8-flash")


def configure(room, routes):
    verify(KICKOFF)
    participants(room)
    remember_sessions(room)
    snapshot = LOCAL / ("switch-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    snapshot.mkdir()
    mandates = {}
    for role, model in routes.items():
        name = role.lower()
        path = REPO / "mandates" / (name + ".md")
        body = path.read_text(encoding="utf-8")
        original = (KICKOFF / "challenges/toy/mandates" / path.name).read_text(encoding="utf-8")
        if body.split("# " + name + "\n", 1)[-1] != original.split("Effort:\n", 1)[-1]:
            raise ValueError("Refusing to overwrite non-sample instructions")
        (snapshot / path.name).write_bytes(path.read_bytes())
        provider = "OpenRouter" if model == NEMOTRON else "Google Gemini API"
        header = f"Harness: OpenCode\nModel: {model}\nProvider: {provider} (hosted)\n"
        mandates[name] = (path, header + body.split("\n", 3)[3])
    config = REPO / "opencode.json"
    if config.exists():
        previous = json.loads(config.read_text(encoding="utf-8"))
        if (set(previous) - {"model", "small_model", "share", "$schema"} or
                previous.get("model") not in ROUTES or previous.get("small_model") not in ROUTES):
            raise ValueError("Review existing OpenCode settings before switching")
        (snapshot / config.name).write_bytes(config.read_bytes())
    exclude = REPO / ".git/info/exclude"
    if "/opencode.json" not in exclude.read_text().splitlines():
        with exclude.open("a") as f:
            f.write("\n/opencode.json\n")
    config.write_text(json.dumps({"model": routes["Implementer"],
                                  "small_model": routes["Coordinator"],
                                  "share": "disabled"}, indent=2), encoding="utf-8")
    (snapshot / "routes.json").write_text(json.dumps(routes, indent=2))
    for role, model in routes.items():
        name = role.lower()
        path, content = mandates[name]
        seat = ["band", "--session", "toy-" + name]
        session = ["--host-session", "default-" + room]
        current = json.loads(run(*seat, "runtime", "settings", *session))
        if current.get("model") == model and path.read_text(encoding="utf-8") == content:
            print(role, model, "unchanged", flush=True)
            continue
        path.write_text(content, encoding="utf-8", newline="\n")
        run(*seat, "agent", "instructions", "set", "--instructions-file", str(path))
        run(*seat, "runtime", "settings", *session, "--model", model)
        run(*seat, "runtime", "template", "set", "--runtime-model", model, "--apply-and-restart")
        settings = json.loads(run(*seat, "runtime", "settings", *session))
        if settings.get("model") != model:
            raise ValueError(f"Verify {role} persisted model before dispatch")
        print(role, model, "saved", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("room")
    for role in ROLES:
        parser.add_argument("--" + role.lower(), choices=ROUTES, default=NEMOTRON)
    parser.add_argument("--google-free-project", action="store_true")
    opts = parser.parse_args()
    if not re.fullmatch("[a-f0-9-]{36}", opts.room):
        parser.error("Provide the exact practice room ID")
    routes = {role: getattr(opts, role.lower()) for role in ROLES}
    if any(m.startswith("google/") for m in routes.values()) and not opts.google_free_project:
        parser.error("Google routes require a confirmed free project")
    try:
        configure(opts.room, routes)
    except subprocess.CalledProcessError as e:
        sys.exit(e.stderr[:350] or f"BAND exit {e.returncode}. Verify all settings before use.")
