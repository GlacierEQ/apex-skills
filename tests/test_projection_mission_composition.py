"""Real same-ledger integration: supervisor and keyed workers share a chain."""
import concurrent.futures
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'skills/apex-orchestration-continuity/scripts/run.py'


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class CompositionTest(unittest.TestCase):
    def test_supervised_action_projects_concurrent_replays_to_same_ledger(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            work = root / 'work'
            work.mkdir()
            db = root / 'ledger.db'
            action = root / 'action'
            check = root / 'check'
            action.write_text('#!' + sys.executable + '\n' + f'''
import concurrent.futures, json, subprocess, sys
from pathlib import Path
cli = {str(CLI)!r}
db = {str(db)!r}
def deliver(i):
    return json.loads(subprocess.check_output([sys.executable, cli, 'ledger-project', '--db', db, '--projection-key', 'case-0', '--event-type', 'EVAL_TERMINAL', '--actor', 'worker', '--payload', '55'], text=True, timeout=15))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    receipts = list(pool.map(deliver, range(8)))
assert sum(r['status']=='APPENDED' for r in receipts)==1
assert sum(r['status']=='REPLAYED' for r in receipts)==7
assert len({{r['event_hash'] for r in receipts}})==1
Path('result.json').write_text(json.dumps(receipts))
''')
            check.write_text('#!' + sys.executable + '\n' + f'''
import hashlib, json, sqlite3, sys
from pathlib import Path
p=Path('result.json')
if not p.is_file(): sys.exit(1)
r=json.loads(p.read_text())
assert len(r)==8 and len({{x['event_hash'] for x in r}})==1
with sqlite3.connect({str(db)!r}) as c:
    rows=c.execute('SELECT r.payload,r.event_hash FROM receipt_projections p JOIN receipts r ON p.receipt_id=r.id WHERE p.projection_key=?',('case-0',)).fetchall()
assert rows==[('55',r[0]['event_hash'])]
''')
            for p in (action,check): p.chmod(0o755)
            plan=root/'plan.json'
            spec=lambda p: {'path':str(p),'sha256':digest(p),'args':[]}
            plan.write_text(json.dumps({'version':1,'mission_id':'composition','steps':[{'id':'eval','cwd':str(work),'artifact':'result.json','check':spec(check),'action':spec(action),'timeout_seconds':30}]}))
            command=[sys.executable,str(CLI),'mission-run','--db',str(db),'--plan',str(plan),'--plan-sha256',digest(plan)]
            first=subprocess.run(command,capture_output=True,text=True,timeout=45)
            self.assertEqual(first.returncode,0,first.stdout+first.stderr)
            self.assertEqual(json.loads(first.stdout)['new_advancements'],1)
            replay=subprocess.run(command,capture_output=True,text=True,timeout=45)
            self.assertEqual(replay.returncode,1,replay.stdout+replay.stderr)
            self.assertEqual(json.loads(replay.stdout)['steps'][0]['status'],'REPLAYED')
            with sqlite3.connect(db) as conn:
                rows=conn.execute('SELECT event_type,actor,payload,recorded_at,parent_hash,event_hash FROM receipts ORDER BY id').fetchall()
                self.assertEqual([r[0] for r in rows],['MISSION_INTENT','EVAL_TERMINAL','MISSION_RESULT'])
                self.assertEqual(conn.execute('SELECT count(*) FROM receipt_projections').fetchone()[0],1)
            head='0'*64
            for event,actor,payload,stamp,parent,h in rows:
                self.assertEqual(parent,head)
                self.assertEqual(h,hashlib.sha256(f'{head}|{event}|{actor}|{payload}|{stamp}'.encode()).hexdigest())
                head=h
            print('COMPOSITION: 8 deliveries, 1 append, 7 replay, 1 advancement, 0 replay advancement, 3 valid chained receipts')

if __name__=='__main__': unittest.main()
