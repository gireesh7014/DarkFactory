"""Prepare fresh Toy seats. No task dispatch, model switching or paid fallback."""
import argparse
import json
import subprocess

import prepare
from workspace import INFRA, REPO, WORK, write_once

EXE = INFRA / "runtime/node_modules/opencode-ai/bin/opencode.exe"
MODEL = "opencode/mimo-v2.6-flash-free"
ROLES = prepare.ROLES


def band(*args):
    return subprocess.run(["band", *args], capture_output=True, encoding="utf-8",
                          check=True, timeout=120).stdout.strip()


def settings(owner):
    return {role: dict(handle=f"@{owner}/{role}", harness="OpenCode",
                       model=MODEL, provider="OpenCode (hosted)", effort="")
            for role in ROLES}


def configure(owner):
    if not EXE.is_file() or not (REPO / ".git").is_dir():
        raise SystemExit("Prepare workspace.py and the local OpenCode runtime first.")
    if subprocess.check_output(["git", "-C", REPO, "status", "--porcelain"]):
        raise SystemExit("Unexpected changes in the practice checkout.")
    if subprocess.run(["git", "-C", REPO, "rev-parse", "--verify", "--quiet", "HEAD"],
                      capture_output=True).returncode == 0:
        raise SystemExit("Existing practice history. Preserve it and use a fresh checkout.")
    seats = settings(owner)
    mandates = prepare.render(seats)
    write_once(WORK / "seats.json", json.dumps(seats, indent=2).encode())
    for name, data in mandates.items():
        write_once(WORK / "mandates" / name, data)
    # Keep provider settings out of Git and pin both model selections explicitly.
    exclude = REPO / ".git/info/exclude"
    if "/opencode.json" not in exclude.read_text().splitlines():
        with exclude.open("a") as handle:
            handle.write("\n/opencode.json\n")
    check_config(create=True)


def check_config(create=False):
    config = {"model": MODEL, "small_model": MODEL, "share": "disabled",
              "enabled_providers": ["opencode"],
              "provider": {"opencode": {"whitelist": [MODEL.split("/")[1]]}}}
    path = REPO / "opencode.json"
    if path.is_file():
        current = json.loads(path.read_text(encoding="utf-8"))
        # OpenCode may add the standard schema and reformat JSON during its probe.
        if current.get("$schema") == "https://opencode.ai/config.json":
            del current["$schema"]
        if current != config:
            raise SystemExit("Unexpected OpenCode settings. Review before creating seats.")
    elif create:
        write_once(path, json.dumps(config, indent=2).encode())
    else:
        raise SystemExit("Missing practice model settings")


def create_args(role, probe):
    args = ["agent", "create", "--session", "toy-" + role, "--name", role.title(),
            "--handle", role, "--description", "Private Toy practice " + role,
            "--transport", "opencode", "--spawn-command", str(EXE),
            "--cwd", str(REPO), "--spawn-cwd", str(REPO), "--runtime-model", MODEL,
            "--git-author-name", role.title(), "--git-author-email", role + "@example.test",
            "--json"]
    args.append("--dry-run" if probe else "--instructions-stdin")
    return args


def install(role, probe):
    content = (WORK / "mandates" / (role + ".md")).read_text(encoding="utf-8")
    result = subprocess.run(["band", *create_args(role, probe)], input=content,
                            capture_output=True, encoding="utf-8", timeout=120)
    if result.returncode:
        raise SystemExit(f"{role} failed. {result.stderr[:400]} {result.stdout[:250]}")
    status = json.loads(result.stdout)
    if not status["ok"] or (not probe and not status["instructions_saved"]):
        raise SystemExit(f"Check {role} in BAND before continuing.")
    if not probe:
        args = ["--session", "toy-" + role, "agent", "access", "set", "--chats", "own"]
        for grant in ("send_as_owner", "credentials", "files_outside_workspace",
                      "manage_agent_runtimes", "create_hosted_agents", "manage_teams",
                      "routines", "provider_programs", "integrations", "manage_chat_people"):
            enabled = grant == "manage_chat_people" and role == "coordinator"
            args.extend(["--grant", grant + ("=on" if enabled else "=off")])
        band(*args, "--yes")
    print(role, "probed" if probe else "created", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["probe", "create"])
    args = parser.parse_args()
    owner = json.loads(band("whoami", "--json"))["handle"].lstrip("@")
    configure(owner)
    existing = band("list")
    if args.action == "create" and any(
            f"[toy-{role}]" in existing or f"{owner}/{role} " in existing for role in ROLES):
        raise SystemExit("Existing practice seat. Refusing to overwrite or repurpose it.")
    for role in ROLES:
        install(role, args.action == "probe")


if __name__ == "__main__":
    main()
