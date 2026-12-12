import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

RUN = Path(__file__).resolve().parents[1] / 'skills/apex-orchestration-continuity/scripts/run.py'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

class MissionRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # macOS temporary paths may traverse /var -> /private/var.
        self.root = Path(self.tmp.name).resolve()
        self.db = self.root / 'mission.db'
        self.plan = self.root / 'plan.json'
    def script(self, name, text):
        p = self.root / name
        p.write_text('#!/bin/sh\nset -eu\n'+text+'\n')
        p.chmod(0o700)
        return {'path':str(p),'sha256':sha(p),'args':[]}
    def step(self, name, action):
        work = self.root / name
        work.mkdir()
        (work/'artifact.txt').write_text('broken\n')
        return {'id':name,'cwd':str(work),'artifact':'artifact.txt',
                'check':self.script(name+'-check','grep -qx fixed artifact.txt'),
                'action':self.script(name+'-action',action),'timeout_seconds':3}
    def save(self, steps):
        self.plan.write_text(json.dumps({'version':1,'mission_id':'test-mission','steps':steps}))
    def invoke(self):
        return subprocess.run([sys.executable,str(RUN),'mission-run','--db',str(self.db),'--plan',str(self.plan),'--plan-sha256',sha(self.plan)],capture_output=True,text=True,timeout=25)
    def rows(self):
        with sqlite3.connect(self.db) as c:
            return c.execute('select event_type,payload from receipts order by id').fetchall()
    def test_noop_fails_then_independent_fix_advances_and_replay_is_not_new(self):
        a=self.step('noop','true')
        b=self.step('repair','printf "fixed\\n" > artifact.txt')
        self.save([a,b]); r=self.invoke()
        self.assertEqual(r.returncode,0,r.stderr)
        report=json.loads(r.stdout)
        self.assertEqual([x['status'] for x in report['steps']],['NO_ADVANCEMENT','ADVANCED'])
        self.assertEqual(report['new_advancements'],1)
        self.assertEqual((self.root/'repair/artifact.txt').read_text(),'fixed\n')
        n=len(self.rows()); replay=self.invoke()
        self.assertEqual(replay.returncode,1,replay.stderr)
        self.assertEqual(json.loads(replay.stdout)['new_advancements'],0)
        self.assertEqual(len(self.rows()),n)
        verify=subprocess.run([sys.executable,str(RUN),'ledger-verify','--db',str(self.db)],capture_output=True,text=True)
        self.assertEqual(verify.returncode,0,verify.stderr)
    def test_already_satisfied_is_not_progress_and_check_is_pinned(self):
        a=self.step('already','printf "unexpected\\n" > artifact.txt')
        (self.root/'already/artifact.txt').write_text('fixed\n'); self.save([a]); r=self.invoke()
        self.assertEqual(r.returncode,1,r.stderr)
        self.assertEqual(json.loads(r.stdout)['steps'][0]['status'],'ALREADY_SATISFIED')
        self.assertEqual((self.root/'already/artifact.txt').read_text(),'fixed\n')
        p=Path(a['check']['path']);p.write_text('#!/bin/sh\nexit 0\n');r=self.invoke()
        self.assertNotEqual(r.returncode,0)
        self.assertEqual((self.root/'already/artifact.txt').read_text(),'fixed\n')
    def test_reconcile_after_intent_without_duplicate_action(self):
        a=self.step('recover','printf "once\\n" >> calls; printf "fixed\\n" > artifact.txt; sleep 10')
        self.save([a]);r=self.invoke()
        self.assertEqual(r.returncode,0,r.stderr)
        x=json.loads(r.stdout)['steps'][0]
        self.assertEqual(x['status'],'ADVANCED_AFTER_UNCERTAIN_ACTION')
        self.assertEqual((self.root/'recover/calls').read_text(),'once\n')
        r=self.invoke();self.assertEqual(r.returncode,1,r.stderr)
        self.assertEqual((self.root/'recover/calls').read_text(),'once\n')
    def test_controller_kill_reconciles_without_running_action_twice(self):
        a=self.step('crash','printf "once\\n" >> calls; printf "fixed\\n" > artifact.txt; sleep 3')
        self.save([a]); cmd=[sys.executable,str(RUN),'mission-run','--db',str(self.db),'--plan',str(self.plan),'--plan-sha256',sha(self.plan)]
        p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            deadline=time.monotonic()+8
            while (self.root/'crash/artifact.txt').read_text()!='fixed\n':
                self.assertIsNone(p.poll());self.assertLess(time.monotonic(),deadline);time.sleep(.02)
            p.kill();p.communicate(timeout=5)
            busy=self.invoke();self.assertEqual(busy.returncode,1,busy.stderr)
            self.assertIn('supervisor busy',busy.stdout)
            time.sleep(3.1)
        finally:
            if p.poll() is None:p.kill();p.communicate()
        self.assertEqual([x[0] for x in self.rows()],['MISSION_INTENT'])
        r=self.invoke();self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['steps'][0]['status'],'ADVANCED_AFTER_UNCERTAIN_ACTION')
        self.assertEqual((self.root/'crash/calls').read_text(),'once\n')
    def test_broken_route_does_not_prevent_other_work(self):
        a=self.step('broken-route','true')
        b=self.step('repair','printf "fixed\\n" > artifact.txt')
        self.save([a,b]);Path(a['action']['path']).write_text('changed executable\n')
        r=self.invoke();self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual([x['status'] for x in json.loads(r.stdout)['steps']],['STEP_ERROR','ADVANCED'])
        self.assertIn('fingerprint mismatch',self.rows()[0][1])
    def test_changed_mission_binding_is_rejected(self):
        a=self.step('repair','printf "fixed\\n" > artifact.txt');self.save([a]);self.assertEqual(self.invoke().returncode,0)
        old=len(self.rows());a['timeout_seconds']=4;self.save([a]);r=self.invoke()
        self.assertEqual(r.returncode,1);self.assertIn('different plan',r.stdout);self.assertEqual(len(self.rows()),old)
    def test_check_cannot_take_credit_for_mutation(self):
        a=self.step('check-mutates','true')
        a['check']=self.script('mutating-check','printf "fixed\\n" > artifact.txt; exit 0')
        self.save([a]);r=self.invoke()
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(json.loads(r.stdout)['new_advancements'],0)
    def test_all_noop_nonzero_and_chain_records_terminal(self):
        a=self.step('noop','true');self.save([a]);r=self.invoke()
        self.assertEqual(r.returncode,1,r.stderr)
        self.assertEqual(json.loads(r.stdout)['steps'][0]['status'],'NO_ADVANCEMENT')
        self.assertEqual([x[0] for x in self.rows()],['MISSION_INTENT','MISSION_RESULT'])

if __name__=='__main__':unittest.main()
