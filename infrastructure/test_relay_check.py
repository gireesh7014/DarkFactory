from datetime import datetime,timezone,timedelta
from dataclasses import replace
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from relay_check import verify,problem
from band_run import RUNS,Sequence
from fresh_exposure import empty_session
from stage_gate import Message
from toy_rehearsal import finished_drill
import start_exposure


class RelayCheck(unittest.TestCase):
    def test_connectivity_failures_never_retry_a_write(self):
        with patch.object(start_exposure,"connected",side_effect=["BAND HTTP 503",None]) as probe, \
             patch.object(start_exposure.time,"sleep"),patch.object(start_exposure,"execute") as execute:
            start_exposure.wait_online(None,90)
            self.assertEqual(probe.call_count,2)
            execute.assert_not_called()

    def test_failed_diagnostic_never_launches_a_stage(self):
        tmp=RUNS.parent/"tmp"
        tmp.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=tmp) as d,patch.object(start_exposure,"RUNS",Path(d)), \
             patch.object(start_exposure,"wait_online"),patch.object(Sequence,"check_inputs",lambda s:setattr(s,"track","toy")), \
             patch.object(start_exposure,"execute") as execute:
            (Path(d)/"toyold").mkdir()
            (Path(d)/"toyold"/"drill.txt").touch()
            def fail(script,*args):
                if script=="relay_check.py":
                    raise subprocess.CalledProcessError(1,script)
            execute.side_effect=fail
            with self.assertRaises(subprocess.CalledProcessError):
                start_exposure.start("toyold","toynew","dfnew",0)
            self.assertEqual(execute.call_args.args,("relay_check.py","toynew","--start"))
            self.assertFalse(any("run" in c.args for c in execute.call_args_list))

    def test_lazy_and_existing_session_checks(self):
        unused=("default-new room=new uuid=- provider=opencode pid=- presence=dormant "
                "binding=detached last_seen=never")
        def check(status):
            return empty_session(status,"new","reviewer",Path.cwd())
        active=unused.replace("uuid=-","uuid=ses_abc").replace("detached","bound")
        with patch("fresh_exposure.subprocess.run") as run:
            self.assertIsNone(check(unused))
            for bad in ["",unused+"\n"+unused,unused.replace("never","today"),
                        unused.replace("dormant","busy"),unused.replace("detached","bound"),
                        active+"\ndefault-old room=old uuid=ses_abc"]:
                with self.assertRaises(ValueError):
                    check(bad)
            run.assert_not_called()
            run.return_value.stdout=b'{"messages":[{}]}'
            with self.assertRaisesRegex(ValueError,"conversation"):
                check(active)
            run.return_value.stdout=b'{"messages":[]}'
            self.assertEqual(len(check(active)),64)

    def test_retired_question_requires_matching_user_and_completed_turns(self):
        tmp=RUNS.parent/"tmp"
        tmp.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=tmp) as d,patch("toy_rehearsal.band") as api:
            old=Sequence(Path(d))
            old.track="toy"
            (old.root/"drill.txt").write_text(problem(),encoding="utf8")
            cfg=dict(room="test",owner="human",agents=dict(Reviewer="r",Coordinator="c",Implementer="i"))
            row=dict(id="1",sender_id="human",sender_type="User",chat_id="test",message_type="text",
                     content="@[[r]] "+problem(),inserted_at="2021-01-01T01:01:01Z")
            task=dict(sender_id="r",chat_id="test",inserted_at="2021-01-01T01:01:10Z")
            for event,expected in [("turn_started",False),("turn_complete",True)]:
                api.return_value=json.dumps(dict(messages=[dict(task,content=json.dumps(dict(event=event)))]))
                self.assertEqual(finished_drill(old,cfg,[row]),expected)
            self.assertFalse(finished_drill(old,cfg,[dict(row,sender_id="other")]))
            self.assertFalse(finished_drill(old,cfg,[dict(row,content="wrong")]))
            old.receipt(1).write_text("stage task")
            self.assertFalse(finished_drill(old,cfg,[row]))

    def test_problem_is_ascii_and_uses_packet_helper(self):
        task=problem()
        self.assertLessEqual(len(task),1600)
        self.assertIn("never call band send directly",task)
        self.assertIn("python -B band_packet.py NOTE",task)
        self.assertFalse(any(ch in task for ch in "\u2013\u2014\u2018\u2019\u201c\u201d"))

    def test_requires_actual_review_and_separate_close(self):
        now=datetime.now(timezone.utc)
        task=problem()
        events=[
            Message(now,"User",{"Reviewer"},task),
            Message(now+timedelta(seconds=1),"Reviewer",{"Coordinator"},"NOTE DRILL VERIFIED Q9\n\n"+task),
            Message(now+timedelta(seconds=2),"Coordinator",{"Implementer","Reviewer"},"NOTE DRILL CLOSED Q9")]
        self.assertTrue(verify(events,task))
        self.assertFalse(verify(events[:-1],task))
        for index,changes in [(0,{"text":"not the task"}),(1,{"targets":{"Reviewer"}}),
                              (1,{"text":"NOTE DRILL VERIFIED Q7\n\n"+task}),(1,{"sender":"Implementer"}),
                              (2,{"sender":"Reviewer"}),(2,{"targets":set()}),(2,{"time":now})]:
            bad=list(events)
            bad[index]=replace(events[index],**changes)
            with self.assertRaises(ValueError):
                verify(bad,task)
