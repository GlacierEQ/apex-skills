"""Exercise real SQLite aborts at canonical CLI boundaries, then reconcile."""
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(os.environ.get('APEX_C198_CLI', Path(__file__).resolve().parents[1]/'skills/apex-orchestration-continuity/scripts/run.py')).resolve()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(*args):
    p = subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True,timeout=20)
    try:
        obj=json.loads(p.stdout)
    except json.JSONDecodeError:
        obj=None
    return {'exit':p.returncode,'output':obj,'stderr':p.stderr}


def rows(db):
    with sqlite3.connect(db) as c:
        return c.execute('select event_type,payload from receipts order by id').fetchall()


class LedgerFailureReconciliation(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.db=self.root/'ledger.db'
        self.assertEqual(call('ledger-append','--db',self.db,'--event-type','SEED','--payload','seed')['exit'],0)

    def test_projection_rollback_and_retry(self):
        def project(key):
            return call('ledger-project','--db',self.db,'--projection-key',key,'--event-type','EVAL','--payload',key)
        self.assertEqual(project('first')['exit'],0)
        with sqlite3.connect(self.db) as c:
            c.execute("CREATE TRIGGER fail_mapping BEFORE INSERT ON receipt_projections WHEN NEW.projection_key='second' BEGIN SELECT RAISE(ABORT,'fixture mapping failure'); END")
        failure=project('second')
        before=rows(self.db)
        with sqlite3.connect(self.db) as c:
            count=c.execute('select count(*) from receipt_projections').fetchone()[0]
            c.execute('DROP TRIGGER fail_mapping')
        retry=project('second')
        replay=project('second')
        chain=call('ledger-verify','--db',self.db)
        print(json.dumps({'case':'projection','failure':failure,'before':before,'mappings_before':count,'retry':retry,'replay':replay,'chain':chain}),flush=True)
        self.assertEqual(len(before),2)
        self.assertEqual(count,1)
        self.assertEqual(retry['output']['status'],'APPENDED')
        self.assertEqual(replay['output']['status'],'REPLAYED')
        self.assertEqual(chain['output']['count'],3)
        self.assertTrue(chain['output']['valid'])
        self.assertEqual(failure['exit'],1)
        self.assertIn(failure['output']['error'],failure['stderr'])
        self.assertEqual(failure['output']['status'],'LEDGER_ERROR')
        self.assertTrue(failure['output']['reconciliation_required'])

    def test_partial_mission_commit_and_recovery(self):
        action=self.root/'action.sh'; check=self.root/'check.sh'
        action.write_text('#!/bin/sh\nprintf "run\\n" >> count\nprintf "fixed\\n" > artifact.txt\n')
        check.write_text('#!/bin/sh\ngrep -qx fixed artifact.txt\n')
        for p in (action,check): p.chmod(0o755)
        def spec(p): return {'path':str(p),'sha256':sha(p),'args':[]}
        steps=[]
        for i in range(2):
            d=self.root/f'work-{i}'; d.mkdir(); (d/'artifact.txt').write_text('broken\n')
            steps.append({'id':f'step-{i}','cwd':str(d),'artifact':'artifact.txt','check':spec(check),'action':spec(action),'timeout_seconds':5})
        plan=self.root/'plan.json'; plan.write_text(json.dumps({'version':1,'mission_id':'failure-test','steps':steps}))
        cmd=('mission-run','--db',self.db,'--plan',plan,'--plan-sha256',sha(plan))
        with sqlite3.connect(self.db) as c:
            c.execute("CREATE TRIGGER fail_second_result BEFORE INSERT ON receipts WHEN NEW.event_type='MISSION_RESULT' AND json_extract(NEW.payload,'$.step_id')='step-1' BEGIN SELECT RAISE(ABORT,'fixture result failure'); END")
        first=call(*cmd)
        interim=[(et,json.loads(p)) for et,p in rows(self.db) if et.startswith('MISSION_')]
        before=[(self.root/f'work-{i}'/'count').read_text() for i in range(2)]
        with sqlite3.connect(self.db) as c: c.execute('DROP TRIGGER fail_second_result')
        resume=call(*cmd); replay=call(*cmd); chain=call('ledger-verify','--db',self.db)
        after=[(self.root/f'work-{i}'/'count').read_text() for i in range(2)]
        print(json.dumps({'case':'mission','failure':first,'interim':interim,'actions_before':before,'resume':resume,'replay':replay,'actions_after':after,'chain':chain}),flush=True)
        self.assertEqual([(e,p['step_id']) for e,p in interim],[('MISSION_INTENT','step-0'),('MISSION_RESULT','step-0'),('MISSION_INTENT','step-1')])
        self.assertEqual(before,['run\n','run\n']); self.assertEqual(after,before)
        self.assertEqual(resume['output']['new_advancements'],1)
        self.assertEqual([s['status'] for s in resume['output']['steps']],['REPLAYED','ADVANCED_AFTER_UNCERTAIN_ACTION'])
        self.assertEqual(replay['output']['new_advancements'],0)
        self.assertTrue(chain['output']['valid']); self.assertEqual(chain['output']['count'],5)
        self.assertEqual(first['exit'],1); self.assertEqual(first['stderr'],'')
        self.assertEqual(first['output']['status'],'MISSION_ERROR')
        self.assertIsNone(first['output']['new_advancements'])
        self.assertTrue(first['output']['reconciliation_required'])

    def test_invalid_db_is_structured(self):
        bad=self.root/'not.db'; bad.write_bytes(b'not a database')
        result=call('ledger-project','--db',bad,'--projection-key','x','--event-type','EVAL','--payload','x')
        print(json.dumps({'case':'invalid-db','failure':result}),flush=True)
        self.assertEqual(result['exit'],1); self.assertIn(result['output']['error'],result['stderr'])
        self.assertEqual(result['output']['status'],'LEDGER_ERROR')
        self.assertEqual(bad.read_bytes(),b'not a database')


if __name__=='__main__': unittest.main()
