# How we built the three-agent factory

A learning guide for Gireesh • Based on [the original 15-file commit](https://github.com/gireesh7014/DarkFactory/commit/11e66effa75252e27c7606d86c2ea5cb5f8d0af8)

Imagine the Implementer says, “I ran my tests. Everything works.” Before you move on, can you tell **which version was tested, who decided what correct means, and what happens if someone finds a mistake?** Those three questions explain most of this project.

Open this file in VS Code and press **Ctrl+Shift+V** for the Markdown preview. Follow the links as you read. The code exercises run from the preparation repository root in PowerShell and need no BAND account or model credits.

**Keep this guide for human learning.** The seats receive their own configured mandates and the authorized task through BAND. This page contains practice examples that do not belong in standing instructions.

## 1. Understand what actually runs

We built a package for configuring three AI coding agents. Two different processes are involved.

```text
BEFORE A RUN   Three Markdown templates + local seat settings
                                  |
                             prepare.py
                                  |
                       Three configured mandates
                                  |
                 A person loads each into its BAND seat

DURING A RUN   Human dispatch in the BAND room
                                  |
                     Coordinator assigns work
                         /                \
                Implementer            Reviewer
                changes files          checks those files
                         \                /
                      Git revision + evidence
                                  |
                      Coordinator reports outcome
```

Run `prepare.py` and it writes files, prints hashes and exits. BAND delivers messages when the seats are running. Each seat's coding runtime provides the tools it can use. The model interprets the mandate and decides which action to take. There is no Python loop in this repository listening for messages.

| Term | Meaning in this project |
| --- | --- |
| Seat | A distinct agent identity in BAND. Two seats can use the same model and still have different jobs. |
| Handle | The address used to reach a seat, such as `@reviewer`. |
| Mandate | The persistent instructions for one seat. They define its authority, inputs, outputs and stopping conditions. |
| Specification | The current task's required behavior. It supplies the facts the Reviewer will check. |
| Handoff | A message that gives another seat enough information to take the next action. |
| Candidate | A proposed version awaiting verification. Before dispatch this means configured mandates. During review it means a proposed application commit. |
| Harness | In a mandate header this means the coding runtime, such as OpenCode. In the organizer's check command it means the program that builds and evaluates a submitted service. |

**Progress so far.** The design, templates, offline helper and tests were committed to `main` in `11e66ef`. The live Toy workflow still needs to be demonstrated. A written instruction can guide a seat, but only a real run can show whether the seat followed it.

## 2. Start with the rules, then make design decisions

First we read your division of responsibilities, the [participant guide](../starfield-buildathon-2026/docs/participant-guide.md) and the [organizers' sample mandates](../starfield-buildathon-2026/challenges/toy/mandates/). We separated requirements from decisions we can revisit during practice.

| Requirement from the guide | How we chose to satisfy it | What this costs |
| --- | --- | --- |
| At least three configured coding seats | Use exactly three with different decision rights. | Only one seat writes application code. |
| Full task and specification in delegated handoffs | Send both workers the complete text, including numbered parts when long. Include it again at review. | More context and tokens. |
| Independent verification | Reviewer derives expected outcomes before reading the implementation and checks the committed revision. | Review takes time even when local tests pass. |
| Sequential stages | Record the accepted folder, freeze it and extend a copy after the next stage begins. | A later design improvement cannot be applied retroactively. |
| No human steering during the submitted stage | Define bounded retries, a replan and a final blocked outcome. | The team may stop without completing the stage. |

The exact repair limit and our rule that every applicable check must pass are team choices. The official minimum can allow a partial score. During practice we can measure whether our stricter policy prevents useful progress.

A useful design exercise is to write down what could go wrong before choosing tools. If two agents edit the same file, assign one owner. If an agent approves its own mistake, separate implementation from review. If nobody can tell which version passed, attach the full Git commit to every verdict.

## 3. Tour all 15 original files

All paths below are relative to `factory/`. The official kickoff package was already present. We left that package and Aaditya's infrastructure untouched.

### Files that describe the design

| File | Why we added it | What to learn from it |
| --- | --- | --- |
| [README.md](README.md) | Gives the team a starting point, integration steps and completion criteria for A1–A7. | Define observable completion criteria before building. |
| [architecture.md](architecture.md) | Assigns planning, writing, checking and final reporting to named owners. Defines access needed from Aaditya. | A role needs explicit limits as well as responsibilities. |
| [communication-protocol.md](communication-protocol.md) | Defines what each message must contain and how to recover from missing, duplicate or stale messages. | Design for unreliable delivery. |
| [verification-strategy.md](verification-strategy.md) | Connects each requirement to an independent observation, revision and verdict. | A passing example leaves other behaviors untested. |
| [parallel-workflow.md](parallel-workflow.md) | Describes which work can overlap and when edits must stop. | Parallelize independent work and protect shared resources. |

### Files that become seat instructions

| File | What the seat does | Decision it must leave to another seat |
| --- | --- | --- |
| [mandates/coordinator.md](mandates/coordinator.md) | Checks membership, opens the authorized specification, assigns work, tracks evidence and closes the stage. | The Reviewer decides whether the candidate passed. |
| [mandates/implementer.md](mandates/implementer.md) | Chooses a design, writes and tests the deliverable, commits changes and repairs verified defects. | The Implementer cannot approve its own revision. |
| [mandates/reviewer.md](mandates/reviewer.md) | Develops independent checks, inspects the committed work, runs official checks and explains its verdict. | The Implementer owns application changes. |

Why repeat key rules in three files? Each seat may only see its own instructions. A rule that appears exclusively in a human design document cannot guide a seat that never reads it.

### Files that prepare and test the configuration

| File | Why it exists |
| --- | --- |
| [seats.example.json](seats.example.json) | Gives both teammates an agreed format for real seat settings, leaving unknown runtime values blank. |
| [prepare.py](prepare.py) | Validates the configuration and replaces every peer mention and header consistently. A manual rename could otherwise leave one seat talking to an old handle. |
| [test_prepare.py](test_prepare.py) | Exercises valid and invalid inputs, generated contents and overwrite protection without launching agents. |
| [.gitignore](.gitignore) | Keeps local settings, generated candidates and Python cache files out of normal Git staging. It cannot hide previously tracked files or protect a secret placed in a tracked document. |

### Files that turn practice into evidence

| File | Why it exists |
| --- | --- |
| [toy-practice.md](toy-practice.md) | Gives you two rehearsal plans, dispatch text and a checklist for observing Stage 1. |
| [workflow-practice-results.md](workflow-practice-results.md) | Separates actual offline results, hypothetical problems and blank fields for live measurements. |
| [submission-notes.md](submission-notes.md) | Maps the eventual report and presentation to evidence you and Aaditya must collect. Final claims wait for the run. |

## 4. Follow one task through the room

This is a **hypothetical walkthrough** based on the [official Toy Stage 1 specification](../starfield-buildathon-2026/challenges/toy/spec/stage-1.md). The letters A and B stand for two different commits. Live messages must use the full IDs. This walkthrough abbreviates the handoffs for teaching.

### Step 1 — Dispatch and assign

Gireesh sends the practice task to the Coordinator. The Coordinator adds the configured seats, checks the shared paths and reads the authorized specification. It sends a complete **ASSIGN** to both workers. Each worker replies **ACK** with its role, scope and starting revision.

The starting revision answers “What are we building on?” An empty repository with no commit yet uses `EMPTY` as the starting point. Once work is submitted for review it must have a real commit.

### Step 2 — Work in parallel

While the Implementer builds the shared counter, the Reviewer designs a check from the words “all clients share the same counter.” The Coordinator maps requirements to evidence and looks for gaps.

| Action | Expected observation | Why this action matters |
| --- | --- | --- |
| Client A resets to 41 | Empty response with status 204 | Creates a known starting point. |
| Client B reads immediately | 41 | Checks that a different client sees the reset without delay. |
| Client B increments with an empty body | 42 | Exercises one supported input form. |
| Client A increments with an empty object | 43 | Exercises the other input form and a different client. |
| Client B reads twice | 43 both times | Checks that reads preserve shared state. |

The Reviewer chooses 41 independently. The expectation comes from arithmetic and the specification. It stays the same even if the Implementer chooses a completely different storage design.

### Step 3 — Freeze a version

The Implementer runs local tests, commits revision A, stops writing and sends **READY** with full requirements and evidence. The Reviewer checks the shared result repository.

```powershell
git rev-parse HEAD
git status --porcelain=v1 --untracked-files=all
```

The first command identifies the checked-out commit. The second reports pending changes and untracked files. Both checks matter. A developer can edit a file without creating a new commit, so the commit ID could still match while the service being tested has changed.

### Step 4 — Find a defect and keep a regression test

Suppose the final read returns 42. The Reviewer finishes active checks and sends **REJECT** for revision A, naming the violated clause, the steps above, the expected 43 and observed 42. This tells the Implementer how to reproduce the failure without prescribing the fix.

The Implementer confirms the failure, adds a test for that sequence, fixes the underlying problem and runs the test again. The case stays in the suite. This is a **regression test**. It warns future developers if a working behavior breaks again.

The Implementer commits revision B and sends **FIXED** with the original defect and before/after evidence. A delayed rejection referring to A cannot authorize more changes to B.

### Step 5 — Verify again and close

The Reviewer verifies B, repeats the failing sequence, exercises other requirements and runs the official cumulative isolated check. The Reviewer records the report path and verifies the checkout again. **ACCEPT** means the Reviewer has evidence for B. **FINAL** means the Coordinator reconciled that evidence, checked the folder and closed the stage.

If the dispatch covered only Stage 1, the team stops. If a later stage was already authorized, the next specification can now be opened. The previous folder remains unchanged.

## 5. What happens when messages or tools fail?

The three identifiers **stage, plan and revision** answer different questions. Which requirements are active? Which assignment is current? Which exact code was checked? An old message can be accurate and still be unsafe to act on.

| Situation | Response | Reason |
| --- | --- | --- |
| Only parts 1 and 3 of 3 arrive | Ask once for part 2 and assemble the full text before acting. | A missing clause could change the entire task. |
| The same assignment arrives twice | Recognize the same stage and plan and avoid starting a second job. | Receiving a message twice should have the same effect as receiving it once. This property is called idempotence. |
| A seat appears silent | Check current activity and request **STATUS** once if needed. | A long-running build may still be active. Repeated pings waste attention. |
| The application gives a reproducibly wrong result | **REJECT** the live revision and return ownership for repair. | The Implementer has an actionable defect. |
| The official checker cannot start because a required tool is unavailable | Report **BLOCK**. The Coordinator sends **HOLD** and confirms activity has stopped. | There is insufficient evidence to decide whether the application works. |

Plan 1 allows two repair submissions. If another repair is needed, the Coordinator can issue one complete replacement assignment for a materially different approach. Plan 2 allows one repair. If no safe approach remains, the Coordinator reports **BLOCKED** and stops. This bounds the number of repairs, but it cannot impose a real timer or wake a disconnected seat.

## 6. Read the Python helper like a developer

Open [prepare.py](prepare.py) beside this section. Read the bottom first, then follow the function calls.

1. **Entry point.** When Python directly runs the file, `if __name__ == "__main__"` calls `prepare(ROOT)`. Importing the module for tests skips that call. This is why you can safely experiment with `render()` alone.
2. **Locate settings.** `Path(__file__).resolve().parent` finds the directory containing the script. The helper reads `seats.local.json` there and turns its JSON text into Python dictionaries. The example file is a blank starting point.
3. **Validate before writing.** `render(seats)` compares the exact set of roles and fields. It checks strings, required values, obvious placeholders and distinct handles. `casefold()` makes `@Reviewer` and `@reviewer` collide. This can prevent a mistaken duplicate identity.
4. **Read a template.** `partition("\n\n")` splits the header from the body at the first empty line. The helper checks the expected role heading and that the body mentions both other roles. If you change the template layout, expect to revisit these checks.
5. **Replace handles.** A regular expression finds each mention in the original body. A callback looks up its configured replacement. Doing this in one pass prevents one replacement from accidentally being replaced a second time.
6. **Build the output in memory.** The script writes the actual harness and model first, includes nonempty effort and provider values, joins the header and body, then encodes the text as UTF-8 bytes. `render()` returns a dictionary mapping filenames to bytes.
7. **Save the candidate.** `prepare()` refuses to overwrite an existing `candidate/` directory. It writes three files under `candidate/mandates/` and prints the SHA-256 hash of each. Matching hashes help you compare exact file contents between machines. They cannot demonstrate that BAND loaded those files.

### Exercise A — Generate a preview without touching your configuration

From the repository root, paste the whole block into PowerShell. The names below are deliberately fictional. The exercise reads the example, modifies it only in memory and prints a preview.

```powershell
@'
import json
import sys
sys.path.insert(0, "factory")
import prepare

example = prepare.ROOT / "seats.example.json"
seats = json.loads(example.read_text(encoding="utf-8"))
for role, seat in seats.items():
    seat["harness"] = "Practice runtime"
    seat["model"] = "demo/" + role

seats["reviewer"]["handle"] = "@qa"
files = prepare.render(seats)
lead = files["coordinator.md"].decode("utf-8")
print("\n".join(lead.splitlines()[:5]))
print("Coordinator mentions @qa:", "@qa" in lead)

seats["reviewer"]["handle"] = "@IMPLEMENTER"
try:
    prepare.render(seats)
except ValueError as error:
    print("Caught expected mistake:", error)
'@ | python -B -
```

You should see the Coordinator's header, a `True` result for the renamed peer and a duplicate-handle error for the Reviewer. Predict what will happen if you remove the first loop. Try it. The required harness and model fields will still be blank.

### Exercise B — Understand the four automated tests

```powershell
python -B -m unittest discover -s factory -v
```

Python's built-in test runner searches `factory/` for test modules. The `-B` option avoids writing Python bytecode caches. Read [test_prepare.py](test_prepare.py) and identify how each test sets up input, calls a function and checks the outcome.

| Test | Bug it would catch |
| --- | --- |
| `test_blank_headers_are_rejected` | A candidate is generated without the seat's runtime or model. |
| `test_bad_seat_data_is_rejected` | Duplicate handles, invalid values, extra fields or a missing seat slip through. |
| `test_exact_headers_and_peer_handles` | A seat gets the wrong model, optional fields or peer addresses after substitution. |
| `test_candidate_is_complete_and_never_overwritten` | Invalid settings leave an output directory, generated bytes or hashes are wrong, or an existing candidate is overwritten. |

The fourth test uses a temporary directory, which lets it exercise real file writes without disturbing your own settings. These four tests cover the helper. A successful result says nothing about actual message delivery, autonomous behavior or the service.

## 7. Integrate the work with Aaditya

There are two separate integration steps. Git makes your files available to each other. BAND brings those instructions, the seats, their tools and the shared workspace together.

1. **Share the preparation files.** Your original package is on `main`. Aaditya can pull it into a clean checkout. Keep your changes under `factory/` and his under `infrastructure/`. The eventual result repository is separate.
2. **Agree on the environment.** For every seat, obtain its actual handle, runtime name, model ID and applicable effort and provider. Confirm the absolute paths of the kickoff package, shared result checkout and check outputs as seen by the seats. A Windows path may look different inside WSL.
3. **Generate the real files.** Follow [Prepare a candidate](README.md#prepare-a-candidate) to copy the JSON example once, supply the actual values and run `python -B factory/prepare.py`. Never enter API keys. Archive an earlier candidate before preparing a replacement.
4. **Load and compare.** Put each configured mandate into its matching BAND seat. Confirm actual permissions, directed replies, Git identities and shared files. A successful preview cannot check these.
5. **Practice.** Follow [the independent Stage 1 dispatch](toy-practice.md#independent-practice-dispatch). Review the evidence and change one thing per attempt. Then run the integrated rehearsal together. You evaluate delegation and review. Aaditya evaluates the runtime, official checks, usage and cost.
6. **Record what happened.** Fill the [results sheet](workflow-practice-results.md) with real revisions, verdicts, interventions and measured times. If no repair occurred, record it as unobserved. Never invent a rejection.
7. **Freeze the proven configuration.** Use a fresh graded room, empty memory and fresh result repository. Only authorized task dispatches go into the submitted run. Afterward, use the [submission worksheet](submission-notes.md) to write your own account from actual evidence.

### Exercise C — Inspect the history yourself

These commands only read Git history. Run them from the preparation root.

```powershell
git show --stat 11e66ef
git show 11e66ef:factory/mandates/reviewer.md
git log --oneline -- factory/
```

The first shows the files introduced together. The second shows the exact historical Reviewer template even if you later edit it. The third shows how the package evolved. This is the same reason a Reviewer asks for an exact revision during a run.

## 8. Build a similar project from scratch

Try a small project outside the competition. Suppose a tool must combine two reading lists, remove exact duplicates and preserve the order in which titles first appeared.

1. **Write the specification.** Decide what counts as a duplicate. Here, titles are compared exactly and case matters.
2. **Predict the output by hand.** For inputs `["Dune", "Emma"]` and `["Emma", "dune"]`, expect `["Dune", "Emma", "dune"]`. Explain why the last item remains.
3. **Assign ownership.** One person or seat defines acceptance and coordinates, one edits the tool, and one writes independent checks. Keep the reading-list details in the task.
4. **Design checks before seeing the solution.** Try empty lists, duplicates within one list, duplicates across lists and mixed capitalization. A sorted output could contain exactly the correct titles yet violate the ordering rule.
5. **Write a handoff.** Include the complete task, allowed files, starting revision, completion criteria and expected evidence. Ask whether a new teammate could begin with that message alone.
6. **Review one committed version.** If a defect appears, capture the smallest failing example, add a regression and recheck a new commit. Use the project's own test command. The hackathon-specific command, packaging and stage rules need adapting for a different environment.
7. **Measure the result.** Count incomplete handoffs, repeated work, genuine bugs caught and time spent waiting. Improve the biggest observed problem first.

### Check your understanding

| Question | Answer |
| --- | --- |
| Why can a correct commit ID still describe the wrong running code? | Local edits or untracked files can affect the build without changing HEAD. |
| Why does the Reviewer begin before the Implementer finishes? | Expected behavior comes from the specification. Independent preparation also saves time. |
| What happens if you run only the Python helper? | You get configured files and hashes. No agent receives a task. |
| When is a failed check a blocker instead of a defect? | When the environment prevents a trustworthy observation and no implementation defect has been established. |
| How do you know your design is reusable? | Try a different task. The role boundaries and handoff logic should survive. Domain rules belong in the new task and tooling details must match its environment. |

**Your next practical milestone** is to observe a real Stage 1 rehearsal and trace one requirement from its original wording through the handoff, the committed revision, the Reviewer's observation and the Coordinator's final report. That single trace will tell you more about the workflow than a long room transcript alone.
