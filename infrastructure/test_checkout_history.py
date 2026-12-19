from pathlib import Path
import subprocess
import tempfile
import unittest

import bootstrap
import checkout_history


class HistoryTests(unittest.TestCase):
    def setUp(self):
        scratch=bootstrap.LOCAL/"tmp"
        scratch.mkdir(parents=True,exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.repo=Path(tmp.name)
        self.git("init","-q","-b","main")
        self.git("config","user.name","Test")
        self.git("config","user.email","offline@example.test")

    def git(self,*args,ok=True):
        result=subprocess.run(["git","-C",self.repo,*args],capture_output=True,text=True)
        if ok:
            self.assertEqual(0,result.returncode,result.stderr)
        else:
            self.assertNotEqual(0,result.returncode)
            self.assertIn("append-only",result.stderr)
        return result.stdout.strip()

    def test_preserve_candidate_and_accept_follow_up(self):
        checkout_history.install(self.repo)
        marker=self.repo/"sample.txt"
        marker.write_text("initial")
        self.git("add","sample.txt")
        self.git("commit","-qm","initial")
        first=self.git("rev-parse","HEAD")
        marker.write_text("revision")
        self.git("add","sample.txt")
        self.git("commit","--amend","--no-verify","-qm","rewrite",ok=False)
        self.assertEqual(first,self.git("rev-parse","HEAD"))
        self.git("commit","-qm","separate revision")
        self.assertEqual(first,self.git("rev-parse","HEAD^"))
        self.git("update-ref","refs/heads/main",first,ok=False)
        self.assertEqual("2",self.git("rev-list","--count","HEAD"))

    def test_no_late_install_or_replacement(self):
        self.git("commit","--allow-empty","-qm","existing")
        with self.assertRaisesRegex(ValueError,"fresh"):
            checkout_history.install(self.repo)
