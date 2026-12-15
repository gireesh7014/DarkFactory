"""Run from WSL with env.sh active. No model calls and no application edits."""
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

from bootstrap import KICKOFF, LOCAL, verify

sys.path.insert(0, str(KICKOFF))
from harness import docker_driver as docker


def command(*args, timeout=60):
    return subprocess.run(args, check=True, capture_output=True, text=True,
                          timeout=timeout).stdout.strip()


def run(root, metrics):
    verify(KICKOFF)
    try:
        command(sys.executable, "-c", "import sys; sys.exit('intentional failure')")
    except subprocess.CalledProcessError as exc:
        metrics["exit_capture"] = exc.returncode == 1 and "intentional failure" in exc.stderr
    try:
        command(sys.executable, "-c", "import time; time.sleep(5)", timeout=0.2)
    except subprocess.TimeoutExpired:
        metrics["timeout_capture"] = True
    fixture = root / "broken"
    fixture.mkdir()
    (fixture / "Dockerfile").write_text("FROM scratch\nCOPY absent-file /absent\n")
    try:
        image = docker.build_image(fixture)
    except docker.DockerError as exc:
        (root / "build-failure.log").write_text(str(exc))
        metrics["build_failure"] = "absent-file" in str(exc)
    else:
        docker.remove_image(image)
        raise RuntimeError("Expected the missing COPY source to fail")

    with ExitStack() as stack:
        network = docker.ensure_internal_network("df-stress-" + uuid.uuid4().hex[:12])
        stack.callback(command, "docker", "network", "rm", network)
        image = docker.build_image(KICKOFF / "scaffold")
        stack.callback(docker.remove_image, image)
        name, _, _ = docker.start_service(image, mode="isolated", network=network)
        stack.callback(docker.stop, name)
        details = json.loads(command("docker", "inspect", name))[0]
        host = details["HostConfig"]
        metrics["limits"] = (host["NanoCpus"] == 2_000_000_000
                             and host["Memory"] == 3 * 1024**3)
        metrics["internal_only"] = (
            list(details["NetworkSettings"]["Networks"]) == [network]
            and json.loads(command("docker", "network", "inspect", network))[0]["Internal"])
        # No packet sent. Check for absence of a default IPv4 route in the service.
        routes = command("docker", "exec", name, "cat", "/proc/net/route")
        metrics["no_default_route"] = not any(
            line.split()[1] == "00000000" for line in routes.splitlines()[1:])
        for key in ("healthy", "restart"):
            if key == "restart":
                command("docker", "restart", "-t", "1", name)
            script = ("from urllib.request import urlopen; import json; "
                      "assert json.load(urlopen('http://localhost:8080/health',timeout=3))"
                      "['status']=='ok'")
            for turn in range(10):
                try:
                    command("docker", "exec", name, "python", "-c", script)
                    metrics[key] = True
                    break
                except subprocess.CalledProcessError:
                    if turn == 9:
                        raise
                    time.sleep(0.5)
    if len(metrics) != 8 or not all(metrics.values()):
        raise RuntimeError("One or more stress checks failed")


if __name__ == "__main__":
    import fcntl
    checks = LOCAL / "band-work/checks"
    checks.mkdir(parents=True, exist_ok=True)
    with (checks / "harness.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        root = checks / ("stress-" + uuid.uuid4().hex[:10])
        root.mkdir()
        metrics = {}
        try:
            run(root, metrics)
        finally:
            (root / "metrics.json").write_text(json.dumps(metrics, indent=2))
            print(root, metrics)
