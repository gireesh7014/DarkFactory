# B1 · Reproduce the execution machine

The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#prepare) governs setup. This checkout already contains the kickoff package. Keep it intact. Use a dedicated, non-admin practice account with no unrelated repositories or secrets for a new deployment. OpenCode runs on the host. A working directory and BAND grants alone do not isolate arbitrary shell commands.

## Windows host

1. Install [WSL2 and Ubuntu](https://learn.microsoft.com/windows/wsl/install) with `wsl --install -d Ubuntu` in elevated PowerShell if absent. Reboot if Windows requests it. Finish Ubuntu's account setup. Check `wsl --list --verbose` for version 2. Set the distro name consistently if it differs from Ubuntu.
2. Install [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) for Linux containers using its WSL2 backend. Start Docker Desktop. The [WSL integration](https://docs.docker.com/desktop/features/wsl/) for Ubuntu can supply a Linux CLI. If Ubuntu has no Docker socket, this setup uses [a local adapter](bin/docker) to the Windows CLI. Keep the preparation checkout on a Windows drive for that adapter. It translates host build and volume paths only. No changes to the official harness.
3. Install Git for Windows, Python 3.12+ for orchestration, and Node with npm. In a new PowerShell in `infrastructure`, run the following, skipping the install if already pinned.

```powershell
npm.cmd install --global opencode-ai@1.19.6
git --version
python --version
node --version
opencode.cmd --version
opencode.cmd auth list
opencode.cmd models opencode
docker desktop start
docker version --format '{{.Server.Os}} {{.Server.Version}}'
```

4. In OpenCode use `/connect` for OpenRouter and Google. Select Gemini API key for a Google AI Studio project confirmed on the free tier. See [OpenCode providers](https://opencode.ai/docs/providers/). Recheck the active project, free route availability and data policy before testing. Keep credentials in the provider login flow. No credentials belong in a prompt, tool output, room, checkout, Git configuration or screenshots.
5. Install [BAND Desktop](https://docs.band.ai/band-desktop/install) for Windows x64, sign in, enable OpenCode under Settings → Integrations and choose the installed executable if detection fails. Skip optional library teams for this run. On 0.6.3 the Windows installer provides the CLI and daemon. The Claude Code plugin is separate and unnecessary for OpenCode. Check General → Version & CLI for matching versions and run from a fresh PowerShell.

```powershell
band --version
band daemon status
band preflight
band doctor
band provider executable list
```

Do not publish their raw output. It may identify the account. If the PATH is stale, relaunch the terminal after opening BAND. On the practice PC the packaged fallback is `$env:LOCALAPPDATA\Band\band.exe`.

## Ubuntu WSL2

Start `wsl -d Ubuntu` from the same directory. On a new Ubuntu installation install missing system prerequisites with `sudo apt-get update` and `sudo apt-get install -y python3 python3-venv git util-linux ca-certificates`. Check `python3 --version` is at least 3.12. For the tested minimal Ubuntu 26.04 x64 install run the following.

```bash
bash browser-libs.sh
bash setup.sh
source env.sh
python -m pip freeze
python stress.py
bash toy.sh baseline isolated
bash toy.sh baseline host
```

The optional browser-libs step downloads Ubuntu packages into the ignored workspace using a local apt index. Skip it on a machine with the Chromium shared libraries installed. The guide also supports `python -m playwright install --with-deps chromium` in the activated Linux venv if you manage system packages. Check `ldd .local/browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell` for any missing libraries.

`bootstrap.py` verifies all 54 files against the supplied manifest and its pinned LF digest. It normalizes CRLF in the private copy only. A mismatch stops setup. Check a new release with the organizers before repinning. Reuse the venv in place. If relocating, create a new workspace and venv. Runners on another Linux host should give `bin/docker` executable permissions if using the WSL adapter. The tested Windows filesystem presents it as executable.

**Done when** the version checks pass, Chromium launches, the CLI shows run/check/usage, Docker reports Linux, the baseline script recognizes the organizer's expected failure in both modes, and all three probes in [B3](workspace-setup.md) succeed. Keep a network connection for downloads, model access, BAND and Docker builds. Only the application at isolated runtime loses outbound access.
