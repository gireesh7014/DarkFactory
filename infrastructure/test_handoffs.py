"""Disposable Git history and simulated BAND deliveries. Never contacts a provider."""
from argparse import Namespace
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import bootstrap
import checkout_history
import packet


class Handoffs(unittest.TestCase):
    seats={r:{"handle":"@example/"+r} for r in set(packet.SENDERS.values())}
    binding={"agents":{role.title():role+"-id" for role in seats},"room":"practice"}

    def setUp(self):
        temp=bootstrap.LOCAL/"tmp"
        temp.mkdir(exist_ok=True,parents=True)
        work=tempfile.TemporaryDirectory(dir=temp)
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)
        self.repo=self.root/"band-work/result"
        self.repo.mkdir(parents=True)
        self.checks=self.repo.parent/"checks"
        self.checks.mkdir()
        (self.root/"track.txt").write_text("toy")
        self.git("init","-q","-b","main")
        self.git("config","user.name","test")
        self.git("config","user.email","test@example.test")
        checkout_history.install(self.repo)
        self.rows=[]
        self.calls=0
        self.real_run=subprocess.run
        for p in [patch.object(packet.subprocess,"run",side_effect=self.fake_run),
                  patch.object(packet,"room_rows",side_effect=lambda *_:list(self.rows)),
                  patch.object(packet.time,"sleep")]:
            p.start()
            self.addCleanup(p.stop)

    def git(self,*args):
        return subprocess.check_output(["git","-C",self.repo,*args],text=True,stderr=subprocess.PIPE).strip()

    def fake_run(self,cmd,*args,**kwargs):
        if cmd[0]!="band":
            return self.real_run(cmd,*args,**kwargs)
        self.calls+=1
        role=cmd[2]
        self.assertEqual(cmd[:5],["band","--session",role,"send","practice"])
        raw=cmd[5]
        for name,seat in self.seats.items():
            raw=raw.replace(seat["handle"],"@[["+name+"-id]]")
        self.rows.append(dict(id=str(self.calls),chat_id="practice",message_type="text",sender_type="Agent",
                              sender_id=role+"-id",content=raw,inserted_at=(datetime.now(timezone.utc)
                              -timedelta(seconds=1)).isoformat()))
        return subprocess.CompletedProcess(cmd,0)

    def send(self,action,commit=None,report=None,stage=1):
        note={"REJECT":"Clause: spec\nRepro: test\nExpected: x\nActual: y\nRegression: test",
              "FIXED":"Defect: test\nBefore: y\nAfter: x\nRegression: pass"}.get(action,"evidence")
        tree=self.git("rev-parse",f"HEAD:stage-{stage}") if action=="FINAL" else None
        args=Namespace(action=action,commit=commit,report=report,plan=1,stage=stage,tree=tree)
        payload="requirements\n"*860
        parts=packet.format_parts(self.seats,action,stage,1,note,commit,tree,report,payload)
        packet.post(self.root,self.repo,self.binding,self.seats,packet.SENDERS[action],args,parts,payload)

    def revision(self,n,body):
        path=self.repo/f"stage-{n}"
        path.mkdir(exist_ok=True)
        (path/"sample.txt").write_text(body)
        self.git("add",f"stage-{n}")
        self.git("commit","-qm",body)
        return self.git("rev-parse","HEAD")

    def report(self,n,sha):
        now=datetime.now(timezone.utc).isoformat()
        path=self.checks/f"report-{n}"
        path.mkdir(exist_ok=True)
        data=dict(state="completed",implementation_stage=str(n),claimed_stage=str(n),
                  highest_contiguous=n,track="toy",mode="isolated",revision=sha,pytest_args=[],
                  stages={str(i):"pass" for i in range(1,n+1)},started_at=now,finished_at=now)
        (path/"report.json").write_text(json.dumps(data))
        return path.name

    def test_four_stages_and_repair(self):
        for n in range(1,5):
            self.send("ASSIGN",stage=n)
            self.send("IACK",stage=n)
            self.send("RACK",stage=n)
            sha=self.revision(n,f"stage {n}")
            self.send("READY",sha,stage=n)
            with self.assertRaises(subprocess.CalledProcessError):
                self.git("commit","--allow-empty","--no-verify","-qm","during review")
            with self.assertRaisesRegex(ValueError,"Last complete action"):
                self.send("READY",sha,stage=n)
            if n==1:
                original=sha
                self.send("REJECT",original)
                sha=self.revision(n,"repair")
                self.send("FIXED",sha)
                with self.assertRaisesRegex(ValueError,"Stale verdict"):
                    self.send("ACCEPT",original,"old")
                with self.assertRaisesRegex(ValueError,"isolated pass"):
                    self.send("ACCEPT",sha,self.report(n,original))
            report=self.report(n,sha)
            self.send("ACCEPT",sha,report,n)
            self.send("FINAL",sha,report,n)
            self.assertEqual("FINAL",packet.confirmed(self.root,n)[-1]["action"])
        self.assertEqual("5",self.git("rev-list","--count","HEAD"))

    def test_unconfirmed_delivery_is_not_resent(self):
        with patch.object(packet,"room_rows",return_value=[]):
            with self.assertRaisesRegex(ValueError,"unconfirmed"):
                self.send("ASSIGN")
        count=self.calls
        self.assertFalse(packet.confirmed(self.root,1))
        self.send("ASSIGN")
        self.assertEqual(self.calls,count)
        with self.assertRaisesRegex(ValueError,"Last complete action"):
            self.send("ASSIGN")
        self.assertEqual(self.calls,count)

    def test_ascii_note_preserves_utf8_question_and_directed_closure(self):
        from relay_check import verify,problem,verify_helper
        from types import SimpleNamespace
        from stage_gate import messages
        task=problem().replace("Q7 was withdrawn.", "Q7 was withdrawn \u2014 it\u2019s gone.")
        (self.root/"room.json").write_text(json.dumps(self.binding))
        (self.root/"seats.json").write_text(json.dumps(self.seats))
        (self.root/"drill.txt").write_text(task,encoding="utf8")
        self.rows.append(dict(id="question",chat_id="practice",message_type="text",sender_type="User",
                              sender_id="owner",content="@[[reviewer-id]] "+task,
                              inserted_at="2020-01-01T00:00:00Z"))
        for role,targets,verb in [("reviewer",["coordinator"],"VERIFIED"),
                                  ("coordinator",["implementer","reviewer"],"CLOSED")]:
            with patch.dict(os.environ,JAM_SESSION=role):
                packet.send_note(self.repo,role,targets,["DRILL",verb,"Q9"])
        self.assertEqual(self.calls,2)
        seq=SimpleNamespace(seats=self.seats,checks=self.checks)
        verify_helper(seq,task)
        with self.assertRaisesRegex(ValueError,"receipt"):
            verify_helper(seq,task+" changed")
        self.assertTrue(verify(messages(self.rows,self.binding["agents"]),task))
        self.assertIn(task.encode(),self.rows[1]["content"].encode())

    def test_short_note_keeps_address_out_of_shell(self):
        (self.root/"room.json").write_text(json.dumps(self.binding))
        (self.root/"seats.json").write_text(json.dumps(self.seats))
        (self.root/"drill.txt").write_text("practice")
        path=self.repo/"band-reviewer.txt"
        path.write_text("NOTE DRILL VERIFIED Q9")
        with patch.dict(os.environ,{"JAM_SESSION":"reviewer"}):
            packet.send_note(self.repo,"reviewer",["coordinator"])
            packet.send_note(self.repo,"reviewer",["coordinator"])
            self.assertEqual(self.calls,1)
            self.assertEqual(self.rows[0]["content"],"@[[coordinator-id]] NOTE DRILL VERIFIED Q9")
            with self.assertRaisesRegex(ValueError,"Wrong sending"):
                packet.send_note(self.repo,"implementer",["coordinator"])
            with self.assertRaisesRegex(ValueError,"peer roles"):
                packet.send_note(self.repo,"reviewer",["outside"])
            for body in ("ACCEPT stage 1 plan 1","NOTE @outside/bad","FINAL stage 2 plan 1"):
                path.write_text(body)
                with self.assertRaises(ValueError):
                    packet.send_note(self.repo,"reviewer",["coordinator"])
        self.assertEqual(self.calls,1)

    def test_plain_words_relay(self):
        (self.root/"room.json").write_text(json.dumps(self.binding))
        (self.root/"seats.json").write_text(json.dumps(self.seats))
        (self.root/"drill.txt").write_text("fixture question")
        with patch.dict(os.environ,{"JAM_SESSION":"reviewer"}):
            for words in [[],["x"*33],["../else"],["@bad"],["foo;bar"]]:
                with self.assertRaises(ValueError):
                    packet.send_note(self.repo,"reviewer",["coordinator"],words)
            packet.send_note(self.repo,"reviewer",["coordinator"],["DRILL","VERIFIED","Q9"])
            self.assertEqual(self.rows[0]["content"],"@[[coordinator-id]] NOTE DRILL VERIFIED Q9\n\nfixture question")
        with patch.dict(os.environ,{"JAM_SESSION":"coordinator"}):
            with self.assertRaisesRegex(ValueError,"directed recipient"):
                packet.send_note(self.repo,"coordinator",["room"],["DRILL","CLOSED","Q9"])
            packet.send_note(self.repo,"coordinator",["implementer","reviewer"],["DRILL","CLOSED","Q9"])
            self.assertEqual(self.rows[1]["content"],"@[[implementer-id]] @[[reviewer-id]] NOTE DRILL CLOSED Q9")
        self.assertEqual(self.calls,2)

    def test_inbox_waits_for_confirmed_room_text(self):
        self.send("ASSIGN")
        receipt=packet.confirmed(self.root,1)[0]
        key=receipt["packet"]
        self.assertIn("--packet "+key,self.rows[0]["content"])
        with patch.object(packet,"confirmed",side_effect=[[],[],[receipt]]):
            self.assertEqual(packet.inbox(self.root,1,key),[row["content"] for row in self.rows])
        self.assertEqual(packet.inbox(self.root,1,key,2),[self.rows[1]["content"]])
        with self.assertRaisesRegex(ValueError,"Part out"):
            packet.inbox(self.root,1,key,3)
        with self.assertRaisesRegex(ValueError,"No verified"):
            packet.inbox(self.root,2,key)
        with self.assertRaisesRegex(ValueError,"exact INBOX"):
            packet.inbox(self.root,1,"../bad")
        (self.checks/f"inbox-{key}.json").write_bytes(b'[]')
        with self.assertRaisesRegex(ValueError,"cache changed"):
            packet.inbox(self.root,1,key)
        self.assertEqual(self.calls,2)

    def test_wrong_target_or_wrong_sender_cannot_confirm(self):
        self.send("ASSIGN")
        parts=packet.format_parts(self.seats,"ASSIGN",1,1,"evidence",payload="requirements\n"*860)
        for key,value in [("sender_id","reviewer-id"),("content","wrong"),("chat_id","other")]:
            rows=[dict(self.rows[0],**{key:value}),*self.rows[1:]]
            with self.assertRaisesRegex(ValueError,"Conflicting"):
                packet.delivered(rows,self.binding,self.seats,"coordinator",parts)

    def test_file_input_and_invalid_body(self):
        path=self.repo/"band-ASSIGN.txt"
        note='The input includes /health, C:\\work\\test and quotes "✓".'
        path.write_text(note,encoding="utf-8-sig")
        self.assertEqual(note,packet.draft(self.repo,"ASSIGN"))
        for body in ("", "  ", "@example/implementer note", "ASSIGN stage 1 plan 1 part 1/2", "x"*32001):
            path.write_text(body)
            with self.assertRaises(ValueError):
                packet.draft(self.repo,"ASSIGN")
