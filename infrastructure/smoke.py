"""Exercise the reviewed Toy launch commands on a clean local clone in WSL."""
import argparse
from contextlib import ExitStack
import fcntl
import json
import re
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from bootstrap import LOCAL

WORK = LOCAL / "band-work"


def command(repo, *args):
    return subprocess.run(args, cwd=repo, check=True, stdout=subprocess.PIPE,
                          text=True, timeout=300).stdout.strip()


def exercise(repo, n, browser, out):
    folder = f"stage-{n}"
    instructions = (repo / folder / "RUN.md").read_text()
    # Check the documented launch recipe without executing text from a Markdown file.
    recipe = ('docker build -t toy-counter ./' + folder +
              ' && docker run --rm --init -p "${PORT:-8080}:8080" -e PORT=8080 toy-counter')
    if recipe not in instructions:
        raise ValueError(f"Inspect {folder}/RUN.md before testing this launch recipe")
    tag = "toy-check-" + uuid4().hex[:12]
    with ExitStack() as cleanup:
        command(repo, "docker", "build", "-t", tag, "./" + folder)
        cleanup.callback(command, repo, "docker", "image", "rm", tag)
        container = command(repo, "docker", "run", "--rm", "--init", "-d",
                            "-p", "127.0.0.1::8080", "-e", "PORT=8080", tag)
        cleanup.callback(command, repo, "docker", "stop", "-t", "1", container)
        address = command(repo, "docker", "port", container, "8080/tcp")
        if not re.fullmatch(r"127\.0\.0\.1:\d+", address):
            raise ValueError("Expected loopback only")
        base = "http://" + address
        for attempt in range(30):
            try:
                with urlopen(base + "/health", timeout=2) as response:
                    assert json.load(response)["status"] == "ok"
                break
            except (URLError, ConnectionError):
                if attempt == 29:
                    raise
                time.sleep(0.5)
        with urlopen(base + "/counter", timeout=3) as response:
            initial = json.load(response)["value"]
        if n == 1:
            with urlopen(base + "/counter/increment", data=b"{}", timeout=3) as response:
                assert json.load(response)["value"] == initial + 1
        else:
            page = browser.new_page()
            cleanup.callback(page.close)
            page.goto(base, timeout=10000)
            value = page.get_by_test_id("counter-value")
            expect(value).to_have_text(str(initial))
            page.get_by_test_id("increment-button").click(timeout=5000)
            expect(value).to_have_text(str(initial + 1))
            page.reload(timeout=10000)
            expect(value).to_have_text(str(initial + 1))
            page.screenshot(path=out / (folder + ".png"), full_page=True)
        print(folder, "health, counter and", "browser click/reload" if n > 1 else "API increment",
              "passed", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("clone", help="Directory name under .local/band-work/clones")
    parser.add_argument("--through", type=int, choices=range(1, 5), default=4,
                        help="Last completed folder for an interim rehearsal")
    opts = parser.parse_args()
    repo = (WORK / "clones" / opts.clone).resolve()
    if repo.parent != (WORK / "clones").resolve() or not (repo / ".git").is_dir():
        parser.error("Expected a fresh validation clone")
    if command(repo, "git", "status", "--porcelain"):
        parser.error("Expected a clean tree")
    out = WORK / "checks" / ("smoke-" + uuid4().hex[:10])
    out.mkdir()
    head = command(repo, "git", "rev-parse", "HEAD")
    print(out, head, flush=True)
    (out / "revision.txt").write_text(head + "\n")
    with (out.parent / "harness.lock").open("a") as lock, sync_playwright() as playwright:
        fcntl.flock(lock, fcntl.LOCK_EX)
        browser = playwright.chromium.launch()
        for n in range(1, opts.through + 1):
            exercise(repo, n, browser, out)
        browser.close()
    (out / "passed.txt").write_text(f"Smoke checks passed through Stage {opts.through}.\n")


if __name__ == "__main__":
    main()
