from datetime import datetime, timedelta, timezone
import unittest
import io
from contextlib import redirect_stdout
import json
import sys
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from band_run import windows_task, Sequence, RUNS, shell_file, dispatch_messages, run_dispatcher, checkout_tools
import sequence
from band_run import options, PRIMARY, verify_empty_checkout, install_transport
from band_run import setup, prepare, save_dispatch_evidence, operator_lock, resume_toy, local_progress
from packet import dispatch_evidence
from packet import check_note, format_parts, SENDERS, DRAFTS, receipt_row
from stage_gate import close_stage, Message
from protocol_review import protocol_events
from dataclasses import replace


class DeliveryTests(unittest.TestCase):
    agents = {"Coordinator": "alpha", "Implementer": "beta", "Reviewer": "gamma"}

    def test_local_progress_waits_after_accept(self):
        (RUNS.parent/"tmp").mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNS.parent/"tmp") as folder:
            seq=Sequence(Path(folder))
            seq.checks.mkdir(parents=True)
            seq.track="toy"
            (seq.root/"track.txt").write_text("toy")
            seq.receipt(1).write_text("DISPATCH stage 1\nBody\n")
            cfg=dict(room="example",owner="owner",agents=self.agents)
            seq.binding.write_text(json.dumps(cfg))
            row=dict(chat_id="example",id="one",sender_type="User",sender_id="owner",
                     message_type="text",inserted_at="2020-01-01T07:00:00Z",
                     content="@[[alpha]] DISPATCH stage 1\nBody")
            with self.assertRaisesRegex(ValueError,"unconfirmed"):
                local_progress(seq)
            save_dispatch_evidence(seq,cfg,1,[row])
            sha="c"*40
            def add(action,t):
                receipt_row(seq.root,1,action,action=action,plan=1,commit=sha,complete=True,
                            ids=[action],report="report",delivered=f"2020-01-01T07:0{t}:00Z")
            add("READY",1)
            add("ACCEPT",4)
            data=dict(state="completed",revision=sha,track="toy",mode="isolated",highest_contiguous=1,
                      implementation_stage="1",claimed_stage="1",stages={"1":"pass"},pytest_args=[],
                      started_at="2020-01-01T07:02:00Z",finished_at="2020-01-01T07:03:00Z",
                      checks={"1":{"passed":8,"collected":8}})
            path=seq.checks/"report"/"report.json"
            path.parent.mkdir()
            path.write_text(json.dumps(data))
            with patch("band_run.band",side_effect=AssertionError("unexpected network access")):
                with redirect_stdout(io.StringIO()) as out:
                    local_progress(seq)
                self.assertIn("Awaiting Coordinator FINAL",out.getvalue())
                self.assertIn("isolated 8/8",out.getvalue())
                add("FINAL",5)
                with redirect_stdout(io.StringIO()) as out:
                    local_progress(seq)
                self.assertNotIn("Awaiting",out.getvalue())
                path.write_text(json.dumps(dict(data,revision="b"*40)))
                with self.assertRaisesRegex(ValueError,"isolated pass"):
                    local_progress(seq)

    def test_history_retries_only_for_cli_errors(self):
        seq=Sequence(RUNS/"offline")
        cfg={"room":"test","agents":self.agents}
        failure=subprocess.CalledProcessError(1,["band","room","messages"])
        for failures,total,exception in [
                ([failure, subprocess.TimeoutExpired("band",2), [self.event("BLOCKED")]],3,ValueError),
                ([failure]*3,3,subprocess.CalledProcessError),
                ([ValueError("bad history")],1,ValueError)]:
            with patch.object(sequence,"history",side_effect=failures) as read, \
                    patch.object(seq,"issued",return_value=1),patch.object(seq,"dispatch") as send, \
                    patch.object(sequence.time,"sleep") as sleep:
                with self.assertRaises(exception):
                    run_dispatcher(seq,cfg,4)
                self.assertIs(sequence.history,read)
                self.assertEqual(read.call_count,total)
                self.assertEqual(sleep.call_count,total-1)
                send.assert_not_called()

    def test_checkout_commands(self):
        seq=Sequence(RUNS/"offline")
        tools=checkout_tools(seq)
        wrapper=tools["band_check.sh"]
        self.assertIn(b'cd ../..\nroot="$PWD"\ntrack=$(cat track.txt)',wrapper)
        task=windows_task("toy",1,seq.kickoff,seq.repo,"wsl.exe -d Ubuntu --exec bash ../../check_stage.sh 1")
        self.assertIn("python -B band_packet.py",task)
        self.assertIn("bash band_check.sh 1",task)
        self.assertIn("never call band send directly",task)
        self.assertIn("strictly plain ASCII",task)
        self.assertNotIn("Use direct room text.",task)
        self.assertFalse(any(ch in task for ch in "\u2013\u2014\u2018\u2019\u201c\u201d"))
        self.assertNotIn("../../",task)
        self.assertNotIn("band-ACTION.txt",task)
        for action in ("ASSIGN","IACK","RACK"):
            self.assertIn(f"band-{action}.txt",task)
        self.assertEqual(set(DRAFTS),{"band-ACTION.txt",*(f"band-{a}.txt" for a in SENDERS)})

    def test_empty_checkout_validates_every_operator_file(self):
        (RUNS.parent/"tmp").mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNS.parent/"tmp") as folder:
            seq=Sequence(Path(folder))
            seq.seats={"coordinator":{"model":PRIMARY}}
            seq.repo.mkdir(parents=True)
            subprocess.run(["git","init","-q",seq.repo],check=True)
            tools=checkout_tools(seq)
            (seq.repo/".git/info/exclude").write_text("opencode.json\nband_packet.py\nband_check.sh\n*.cache\n")
            (seq.repo/"opencode.json").write_text(json.dumps(options(seq,PRIMARY)))
            for name,data in tools.items():
                (seq.repo/name).write_bytes(data)
            verify_empty_checkout(seq)
            self.assertEqual(seq.inspect([],{"agents":self.agents}),[])
            seq.checks.mkdir()
            seq.receipt(1).write_text("offline")
            receipt_row(seq.root,1,"REJECT stage 1 plan 1 commit "+"a"*40)
            receipt_row(seq.root,1,"FIXED stage 1 plan 1 commit "+"b"*40)
            cmd=[sys.executable,"-B","band_packet.py","STATE"]
            view=subprocess.check_output([*cmd,"1"],cwd=seq.repo,text=True)
            self.assertIn("Checkout: clean",view)
            self.assertIn("strictly plain ASCII",view)
            self.assertIn("never call band send directly",view)
            self.assertFalse(any(ch in view for ch in "\u2013\u2014\u2018\u2019\u201c\u201d"))
            self.assertLess(view.index("a"*40),view.index("b"*40))
            self.assertNotEqual(0,subprocess.run([*cmd,"2"],cwd=seq.repo,capture_output=True).returncode)
            extra=seq.repo/"unexpected.cache"
            extra.touch()
            with self.assertRaises(ValueError):
                verify_empty_checkout(seq)
            extra.unlink()
            (seq.repo/"band_check.sh").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"helper mismatch"):
                verify_empty_checkout(seq)

    def test_parked_templates_only_for_new_toy(self):
        (RUNS.parent/"tmp").mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNS.parent/"tmp") as folder, patch.object(sys,"path",list(sys.path)):
            seq=Sequence(Path(folder)/"newtoy")
            parked={role:dict(handle="@example/earlier-"+role,effort="") for role in prepare.ROLES}
            with self.assertRaisesRegex(ValueError,"Toy practice only"):
                setup(seq,"exposure","github-copilot/auto","example",True,parked=parked)
            self.assertFalse(seq.root.exists())
            setup(seq,"toy","github-copilot/auto","example",True,parked=parked)
            providers=json.loads((seq.repo/"opencode.json").read_bytes())["providers"]
            self.assertEqual(set(providers),{"opencode","openrouter","github-copilot"})
            for entry in providers.values():
                self.assertEqual(entry,{"settings":{"timeout":120000,"headerTimeout":45000,"chunkTimeout":45000}})
            for role in prepare.ROLES:
                self.assertEqual(seq.seats[role]["handle"],parked[role]["handle"])
            for name,data in prepare.render(seq.seats).items():
                self.assertEqual((seq.root/"mandates"/name).read_bytes(),data)
            install_transport(seq)
            self.assertFalse(seq.issued())
            (seq.root/"provider-timeouts.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"Unexpected provider time"):
                verify_empty_checkout(seq)

    def test_dispatch_proof_requires_exact_directed_room_history(self):
        (RUNS.parent/"tmp").mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNS.parent/"tmp") as folder:
            seq=Sequence(Path(folder))
            seq.checks.mkdir(parents=True)
            cfg=dict(room="example",owner="owner",agents=self.agents)
            seq.binding.write_text(json.dumps(cfg))
            seq.receipt(1).write_text("DISPATCH stage 1\nBody\n")
            row=dict(chat_id="example",id="one",sender_type="User",sender_id="owner",
                     message_type="text",inserted_at="2026-12-19T10:00:00Z",
                     content="@[[alpha]] DISPATCH stage 1\nBody")
            self.assertFalse(save_dispatch_evidence(seq,cfg,1,[]))
            self.assertIsNone(dispatch_evidence(seq.root,1))
            for patch_fields in [dict(sender_id="other"),dict(chat_id="other"),
                                 dict(content=row["content"].replace("alpha","beta")),
                                 dict(content=row["content"]+"!")]:
                with self.assertRaises(ValueError):
                    save_dispatch_evidence(seq,cfg,1,[dict(row,**patch_fields)])
            with self.assertRaisesRegex(ValueError,"Unexpected human"):
                save_dispatch_evidence(seq,cfg,1,[row,dict(row,id="two")])
            self.assertTrue(save_dispatch_evidence(seq,cfg,1,[row]))
            self.assertEqual(dispatch_evidence(seq.root,1)["id"],"one")
            seq.track="toy"
            (seq.root/"launch.json").write_text(json.dumps(dict(
                track="toy",through=4,started=(datetime.now(timezone.utc)-timedelta(minutes=5)).isoformat())))
            with operator_lock(seq.root):
                with self.assertRaisesRegex(ValueError,"operator"):
                    with operator_lock(seq.root):
                        self.fail("second operator")
            with operator_lock(seq.root),patch("band_run.history",return_value=[row]) as get, \
                    patch("band_run.run_dispatcher") as observe,patch.object(seq,"dispatch") as send:
                resume_toy(seq,cfg)
                self.assertEqual(observe.call_args.args[:3],(seq,cfg,4))
                self.assertTrue(14090<observe.call_args.args[3]<=14100)
                for bad in ([],[dict(row,id="wrong")],[dict(row,content=row["content"]+"!")],
                            [row,self.event("NOTE — BLOCKED stage 1")]):
                    get.return_value=bad
                    with self.assertRaises(ValueError):
                        resume_toy(seq,cfg)
                get.return_value=[row]
                (seq.root/"interrupted.json").write_text("{}")
                with self.assertRaisesRegex(ValueError,"Archived"):
                    resume_toy(seq,cfg)
                self.assertEqual(observe.call_count,1)
                send.assert_not_called()
            seq.receipt(1).write_text("changed")
            with self.assertRaisesRegex(ValueError,"receipt differs"):
                dispatch_evidence(seq.root,1)

    def test_root_drafts_are_ignored_only_in_root(self):
        (RUNS.parent/"tmp").mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=RUNS.parent/"tmp") as folder:
            seq=Sequence(Path(folder))
            seq.seats={"coordinator":{"model":PRIMARY}}
            seq.repo.mkdir(parents=True)
            subprocess.run(["git","init","-q",seq.repo],check=True)
            (seq.repo/".git/info/exclude").write_text("/opencode.json\n")
            (seq.repo/"opencode.json").write_text(json.dumps(options(seq,PRIMARY)))
            install_transport(seq)
            for draft in DRAFTS:
                (seq.repo/draft).write_text("note")
            status=["git","-C",seq.repo,"status","--porcelain","-uall"]
            self.assertFalse(subprocess.check_output(status))
            with self.assertRaises(ValueError):
                verify_empty_checkout(seq)
            (seq.repo/"stage-1").mkdir()
            for path in ["stage-1/band-ACTION.txt","stage-1/band-IACK.txt","band-OTHER.txt"]:
                (seq.repo/path).touch()
                self.assertIn("?? "+path,subprocess.check_output(status,text=True))
    @staticmethod
    def event(body):
        return {"id":"event-1", "messageType":"text", "senderType":"Agent",
                "senderId":"alpha", "insertedAt":"2026-12-16T19:23:35Z",
                "content":"@[[beta]] @[[gamma]] " + body}

    def test_dispatcher_stops_on_formatted_block(self):
        seq = Sequence(RUNS/"offline")
        original = sequence.messages
        for header in ("**BLOCKED — stage 1 plan 1.**", "BLOCKED", "### __Blocked__",
                       "NOTE \u2014 BLOCKED stage 1 plan 2.", "NOTE Stage 1 status: BLOCKED.", "Stage 1 is **BLOCKED**."):
            with self.subTest(header=header), patch.object(seq,"issued",return_value=1), \
                    patch.object(sequence,"history",return_value=[self.event(header)]), \
                    patch.object(sequence.time,"sleep",side_effect=AssertionError("still waiting")), \
                    patch.object(seq,"dispatch") as send:
                with self.assertRaisesRegex(ValueError, "No further dispatch"):
                    run_dispatcher(seq,{"room":"test", "agents":self.agents},4)
                send.assert_not_called()
                self.assertIs(sequence.messages, original)

    def test_dispatch_guard_preserves_status_and_packet(self):
        for body in ("READY stage 1 plan 1", "ASSIGN stage 1 plan 1 part 1/1\nBLOCKED on failure.",
                     "No stage is blocked", "BLOCKEDNESS", "FINAL stage 1 plan 1"):
            rows = [self.event(body)]
            self.assertEqual(dispatch_messages(rows,self.agents),sequence.messages(rows,self.agents))

    def test_verdict_and_repair_evidence(self):
        for action, labels in [("REJECT", ["Clause","Repro","Expected","Actual","Regression"]),
                               ("FIXED", ["Defect","Before","After","Regression"])]:
            with self.assertRaisesRegex(ValueError, "Nothing sent"):
                check_note(action,"probe short reject note")
            for label in labels:
                note="\n".join(k+": "+("pass" if k!=label else "") for k in labels)
                with self.assertRaisesRegex(ValueError, "Nothing sent"):
                    check_note(action,note)
            check_note(action,"\n".join(k+": evidence" for k in labels))

    def test_numbered_packets_and_repair_meet_original_gate(self):
        for n in range(1,5):
            with self.subTest(stage=n):
                self.check_stage(n)

    def check_stage(self,n):
        seq=Sequence(RUNS/"offline")
        task=windows_task("toy",n,seq.kickoff,seq.repo,"example")
        self.assertIn("No previous ACCEPT" if n==1 else f"separate FINAL for stage {n-1}",task)
        spec="\n\n".join(f'| example {i} | "A & B" | x → y |\n| --- | --- | --- |'
                          for i in range(640))
        roster={r:{"handle":"@example/"+r+"-unique"} for r in set(SENDERS.values())}
        start=datetime.now(timezone.utc)
        events=[Message(start,"User",frozenset(["Coordinator"]),task)]
        for k,action in enumerate(("ASSIGN","IACK","RACK","READY","REJECT","FIXED","ACCEPT","FINAL")):
            sender=SENDERS[action]
            evidence={"REJECT":"Clause: a\nRepro: b\nExpected: c\nActual: d\nRegression: e",
                      "FIXED":"Defect: a\nBefore: d\nAfter: c\nRegression: e"}.get(action,"Seat's own evidence")
            lines=format_parts(roster, action, n, 1, evidence, ("a" if k<5 else "b")*40,
                               "c"*40,"one-isolated-report",task+"\n\n"+spec)
            if action in ("READY","FIXED","ASSIGN"):
                self.assertGreater(len(lines),3)
            for line in lines:
                targets=[]
                while line.startswith("@"):
                    address,line=line.split(" ",1)
                    targets.append(next(r.title() for r,s in roster.items() if s["handle"]==address))
                if action not in ("IACK","RACK"):
                    self.assertEqual(set(targets),{r.title() for r in roster}-{sender.title()})
                events.append(Message(start+timedelta(seconds=len(events)),sender.title(),
                                      frozenset(targets),line.strip()))
        final=close_stage(n,events,task,spec)
        self.assertEqual(final.stage,n)
        self.assertEqual((final.commit,final.tree),("b"*40,"c"*40))

    def test_required_evidence(self):
        roster={r:{"handle":"@example/"+r} for r in set(SENDERS.values())}
        for name in ("READY","ASSIGN","ACCEPT","REJECT","FINAL"):
            with self.assertRaises(ValueError):
                format_parts(roster,name,1,1,"example")

    def test_only_matching_status_after_complete_packet(self):
        t=datetime.now(timezone.utc)
        sha="b"*40
        tree="a"*40
        prefix=f"READY stage 1 plan 1 commit {sha}"
        a=Message(t,"Implementer",frozenset(["Coordinator","Reviewer"]),prefix+" part 1/2\nfull")
        b=replace(a,text=prefix+" part 2/2\ntask")
        c=Message(t,"Coordinator",frozenset(["Implementer","Reviewer"]),
                  prefix+f" is frozen on branch main in the result repo; tree {tree}, reviewed")
        def evaluate(rows):
            return list(protocol_events(1,rows,lambda revision:tree))
        self.assertEqual(evaluate([a,b,c]),[a,b])
        for events in ([c],[a,c],[a,b,replace(c,text=c.text.replace(tree,"c"*40))],
                       [a,b,replace(c,text=c.text.replace(sha,"f"*40))],
                       [a,b,replace(c,sender="Implementer")],
                       [a,b,replace(c,text=c.text+"\nACCEPT stage 1")],
                       [a,b,replace(c,text=prefix+" part 1/1\nfake")],
                       [a,b,replace(c,text=c.text+" Permission needed:")],
                       [a,b,replace(c,text="BLOCKED"),c]):
            self.assertEqual(evaluate(events),events)

    def test_serialized_wsl_environment(self):
        script=shell_file()
        for text in (b"flock -n",b"../../../env.sh",b"--mode isolated",b'--track "$track"'):
            self.assertIn(text,script)

    def test_delivery_discussion_needs_previous_complete_packet(self):
        t=datetime.now(timezone.utc)
        a=Message(t,"Coordinator",frozenset(["Implementer","Reviewer"]),
                  "ASSIGN stage 1 plan 1 part 1/2\nstart")
        b=replace(a,text="ASSIGN stage 1 plan 1 part 2/2\nend")
        q=Message(t,"Implementer",frozenset(["Coordinator"]),
                  "ASSIGN stage 1 plan 1 arrived as part 1/2. Please confirm part two.")
        reply=replace(a,targets={"Implementer"},text="ASSIGN stage 1 plan 1 part 2/2 was sent earlier.")
        summary=replace(a,targets={"unknown"},text="ASSIGN stage 1 plan 1 sent to both workers.")
        def classify(rows):
            return list(protocol_events(1,rows,lambda _:None))
        self.assertEqual(classify([a,b,q,reply,summary]),[a,b])
        for invalid in ([a,q],[q],[a,b,a],[a,b,replace(q,sender="User")],[a,summary],
                        [a,b,replace(summary,text=summary.text+"\nnew orders")],
                        [a,b,replace(summary,sender="Reviewer")],
                        [a,b,replace(q,targets={"Reviewer"})],
                        [a,b,replace(reply,text="ASSIGN stage 1 plan 1 part 2/2\nmore")],
                        [a,b,replace(q,text=q.text+" BLOCKED")],
                        [a,b,replace(q,text=q.text+"\nACCEPT stage 1")],
                        [a,b,replace(q,text=q.text.replace("1/2","2/3"))],
                        [a,b,replace(q,text=q.text.replace("plan 1","plan 2"))]):
            self.assertEqual(classify(invalid),invalid)
        sha="d"*40
        ready=replace(q,targets={"Reviewer","Coordinator"},
                      text=f"READY stage 1 plan 1 commit {sha} part 1/1\nreport")
        receipt=replace(q,text=f"READY sent for stage 1, plan 1, commit {sha}.")
        self.assertEqual(classify([a,b,ready,receipt]),[a,b,ready])
        self.assertEqual(classify([a,b,receipt]),[a,b,receipt])
        wrong=replace(receipt,text=receipt.text.replace(sha,"a"*40))
        self.assertEqual(classify([ready,wrong]),[ready,wrong])
