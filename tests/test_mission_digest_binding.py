"""Regression for the gap between recorded digest and independent check.

Run from repository root. The fixture schedules a real non-cooperating writer
at the artifact observation boundary; execution, checks and ledger are real.
"""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get('APEX_TEST_ROOT', Path(__file__).resolve().parents[1])).resolve()
RUN = ROOT / 'skills/apex-orchestration-continuity/scripts/run.py'

WRAPPER = r'''
import hashlib,sys,subprocess
from pathlib import Path
sys.path.insert(0,sys.argv.pop(1))
import run
mission_run=run._local_runtime_module("mission_run")
mode=sys.argv.pop(1)
original=mission_run.artifact_hash
trigger=hashlib.sha256(('broken\n' if mode=='baseline' else 'intermediate\n').encode()).hexdigest()
seen=0

def interleaved(step,cwd):
    global seen
    observed=original(step,cwd)
    if observed==trigger:
        seen+=1
        # read_plan performs the first hash; execute_step's observation is next
        if mode in ('baseline','recovery','replay') and seen==2 or mode=='normal' and seen==1:
            subprocess.run([sys.executable,'-c',"from pathlib import Path; Path('artifact').write_text('fixed\\n')"],cwd=cwd,check=True)
    return observed
mission_run.artifact_hash=interleaved
sys.exit(run.main(sys.argv[1:]))
'''


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class DigestBindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.work=self.root/'work'; self.work.mkdir()
        self.artifact=self.work/'artifact'; self.artifact.write_text('broken\n')
        self.db=self.root/'ledger.db'; self.plan=self.root/'plan.json'
        self.action=self.script('action','printf "intermediate\\n" > artifact; printf "once\\n" >> calls')
        self.check=self.script('check','grep -Eq "^(fixed|intermediate)$" artifact')
        self.save()
    def script(self,name,body):
        p=self.root/name; p.write_text('#!/bin/sh\nset -eu\n'+body+'\n');p.chmod(0o700)
        return {'path':str(p),'sha256':sha(p),'args':[]}
    def save(self):
        self.plan.write_text(json.dumps({'version':1,'mission_id':'digest-binding','steps':[{'id':'step','cwd':str(self.work),'artifact':'artifact','action':self.action,'check':self.check,'timeout_seconds':5}]}))
    def invoke(self,mode=None):
        cmd=[sys.executable,str(RUN)] if mode is None else [sys.executable,'-c',WRAPPER,str(RUN.parent),mode]
        return subprocess.run(cmd+['mission-run','--db',str(self.db),'--plan',str(self.plan),'--plan-sha256',sha(self.plan)],capture_output=True,text=True,timeout=20)
    def events(self):
        with sqlite3.connect(self.db) as conn:
            return conn.execute('select event_type,payload from receipts order by id').fetchall()
    def assert_rejected(self,result):
        report=json.loads(result.stdout)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertEqual(report['new_advancements'],0,report)
        self.assertEqual(report['steps'][0]['status'],'STEP_ERROR',report)
        self.assertIn(report['steps'][0]['error'], ('artifact changed before independent check','independent check modified target artifact'))
    def test_normal_postcheck_cannot_certify_different_digest(self):
        self.assert_rejected(self.invoke('normal'))
        self.assertEqual([e[0] for e in self.events()],['MISSION_INTENT','MISSION_DIAGNOSTIC'])
        self.assertEqual(self.artifact.read_text(),'fixed\n')
    def test_baseline_change_cannot_be_already_satisfied(self):
        self.assert_rejected(self.invoke('baseline'))
        self.assertFalse((self.work/'calls').exists())
    def test_replay_cannot_certify_a_different_digest(self):
        first=self.invoke(); self.assertEqual(first.returncode,0,first.stderr)
        self.assert_rejected(self.invoke('replay'))
        self.assertEqual((self.work/'calls').read_text(),'once\n')
        self.assertEqual(len(self.events()),2)
    def test_recovery_cannot_certify_a_different_digest(self):
        # Real first invocation creates intent and a postcheck failure, not a
        # terminal success. The controlled writer produces a fresh race on recovery.
        first=self.invoke('normal'); self.assert_rejected(first)
        self.artifact.write_text('intermediate\n')
        self.assert_rejected(self.invoke('recovery'))
        self.assertEqual((self.work/'calls').read_text(),'once\n')
        self.assertEqual([e[0] for e in self.events()],['MISSION_INTENT','MISSION_DIAGNOSTIC','MISSION_DIAGNOSTIC'])

if __name__=='__main__': unittest.main()
