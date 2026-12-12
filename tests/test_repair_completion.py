import hashlib
import json
import os
import shutil
import sqlite3
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / 'skills/apex-orchestration-continuity/scripts/run.py'

@unittest.skipUnless(shutil.which("git"), "real Git integration requires Git; no-Git behavior is tested separately")
class RepairCompletion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'Fixture')
        self.source = self.repo / 'runtime.py'
        self.source.write_text('print("unsafe")\n')
        self.git('add', '.'); self.git('commit', '-qm', 'old behavior')
        self.git('switch', '-qc', 'repair')
        self.source.write_text('print("safe")\n')
        self.git('add', '.'); self.git('commit', '-qm', 'repair behavior')
        self.repair = self.git('rev-parse', 'HEAD').strip()
        self.git('switch', '-q', 'main')
        self.consumer = self.root / 'installed.py'
        self.consumer.write_text('print("safe")\n')
        self.regression = self.root / 'regression.py'
        self.regression.write_text('from pathlib import Path\nimport subprocess, sys\nassert subprocess.check_output([sys.executable, "runtime.py"], text=True).strip() == "safe"\n')
        self.probe = self.root / 'probe.py'
        self.probe.write_text('import subprocess, sys\nassert subprocess.check_output([sys.executable, sys.argv[1]], text=True).strip() == "safe"\n')
        self.db = self.root / 'ledger.db'
        for executable in (self.regression,self.probe):
            executable.write_text('#!'+sys.executable+'\n'+executable.read_text())
            executable.chmod(0o700)

    def git(self, *args):
        return subprocess.check_output(['git','-C',str(self.repo),*args], text=True, stderr=subprocess.STDOUT)

    def spec(self,path,args=()):
        return {'path':str(path.resolve()), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(), 'args':list(args)}

    def command(self, name, code):
        p=self.root/name
        p.write_text('#!'+sys.executable+'\n'+code+'\n')
        p.chmod(0o700)
        return self.spec(p)

    def invoke(self, extra=(), regression=None, probe=None):
        reg = regression or self.spec(self.regression)
        op = probe or self.spec(self.probe,[str(self.consumer)])
        p = subprocess.run([sys.executable,str(CLI),'repair-verify','--repo',str(self.repo),'--repair',self.repair,'--target','refs/heads/main','--source','runtime.py','--consumer',str(self.consumer),'--regression-json',json.dumps(reg),'--probe-json',json.dumps(op),'--db',str(self.db),*extra],capture_output=True,text=True)
        self.assertTrue(p.stdout.startswith('{'),p.stderr)
        return p.returncode,json.loads(p.stdout)

    def merge(self):
        self.git('merge','--ff-only','repair')

    def test_unmerged_repair_keeps_mission_open(self):
        rc,r = self.invoke()
        self.assertNotEqual(rc,0)
        self.assertEqual(r['status'],'OPEN')
        self.assertIn('integrate_repair',r['next_actions'])
        self.assertTrue(r['checks']['regression']['attempted'])
        self.assertTrue(r['checks']['operational']['attempted'])

    def test_real_integrated_installed_and_operational_pass(self):
        self.merge();rc,r=self.invoke()
        self.assertEqual(rc,0,r)
        self.assertEqual(r['status'],'LOCAL_VERIFIED')
        self.assertEqual(r['next_actions'],[])
        self.assertEqual(r['checks']['consumer']['sha256'],hashlib.sha256(self.consumer.read_bytes()).hexdigest())
        p=subprocess.run([sys.executable,str(CLI),'ledger-verify','--db',str(self.db)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stdout)
        self.assertEqual(json.loads(p.stdout)['count'],1)

    def test_wrong_consumer_does_not_close(self):
        self.merge();self.consumer.write_text('print("unsafe")\n');rc,r=self.invoke()
        self.assertNotEqual(rc,0);self.assertIn('propagate_consumer',r['next_actions']);self.assertIn('repair_operational_behavior',r['next_actions'])

    def test_missing_consumer_does_not_close(self):
        self.merge();self.consumer.unlink();rc,r=self.invoke()
        self.assertNotEqual(rc,0);self.assertIn('propagate_consumer',r['next_actions'])

    def test_dirty_target_rejected_even_if_regression_passes(self):
        self.merge();(self.repo/'untracked.txt').write_text('unexpected');rc,r=self.invoke()
        self.assertNotEqual(rc,0);self.assertIn('reconcile_checkout',r['next_actions'])

    def test_failed_regression_does_not_prevent_operational_probe(self):
        self.merge();rc,r=self.invoke(regression=self.command('failed-regression','raise SystemExit(9)'))
        self.assertNotEqual(rc,0);self.assertIn('repair_regression',r['next_actions']);self.assertEqual(r['checks']['operational']['exit_code'],0)

    def test_repair_ref_must_be_real_commit(self):
        self.repair='f'*40;rc,r=self.invoke()
        self.assertNotEqual(rc,0);self.assertIn('recover_git_evidence',r['next_actions'])

    def test_post_probe_mutation_cannot_close(self):
        self.merge();rc,r=self.invoke(probe=self.command('mutate-source','from pathlib import Path; Path("runtime.py").write_text("changed")'))
        self.assertNotEqual(rc,0);self.assertIn('reconcile_checkout',r['next_actions'])

    def test_consumer_mutation_cannot_close(self):
        self.merge();rc,r=self.invoke(probe=self.command('mutate-consumer',f'from pathlib import Path; Path({str(self.consumer)!r}).write_text("changed")'))
        self.assertNotEqual(rc,0);self.assertIn('propagate_consumer',r['next_actions'])

    def test_probe_timeout_still_records_open(self):
        self.merge();rc,r=self.invoke(extra=['--timeout','0.2'],probe=self.command('slow-probe','import time; time.sleep(5)'))
        self.assertNotEqual(rc,0);self.assertIn('repair_operational_behavior',r['next_actions']);self.assertEqual(r['checks']['operational']['status'],'timeout')

    def test_pinned_probe_drift_does_not_close(self):
        self.merge(); spec=self.spec(self.probe,[str(self.consumer)])
        self.probe.write_text('#!'+sys.executable+'\nraise SystemExit(0)\n')
        rc,r=self.invoke(probe=spec)
        self.assertNotEqual(rc,0);self.assertIn('repair_operational_behavior',r['next_actions'])
        self.assertEqual(r['checks']['regression']['status'],'pass')
        self.assertIn('fingerprint mismatch',r['checks']['operational']['error'])

    def test_corrupt_ledger_cannot_record_verified_completion(self):
        self.merge();self.assertEqual(self.invoke()[0],0)
        with sqlite3.connect(self.db) as c:
            c.execute("update receipts set payload='tampered' where id=1")
        rc,r=self.invoke()
        self.assertNotEqual(rc,0);self.assertIn('recover_receipt_persistence',r['next_actions'])
        self.assertIn('receipt chain corrupt',r['receipt_error'])
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute('select count(*) from receipts').fetchone()[0],1)

    def test_reverted_repair_cannot_close_with_pass_results(self):
        self.merge();self.source.write_text('print("unsafe")\n')
        self.git('add','.');self.git('commit','-qm','revert')
        self.consumer.write_text('print("unsafe")\n')
        rc,r=self.invoke(regression=self.command('trivial-regression','raise SystemExit(0)'),probe=self.command('trivial-probe','raise SystemExit(0)'))
        self.assertNotEqual(rc,0);self.assertIn('reconcile_repair_source',r['next_actions'])

class RepairPortability(unittest.TestCase):
    def test_missing_git_preserves_independent_probes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            repo = root / 'repo'; repo.mkdir()
            db = root / 'ledger.db'
            consumer = root / 'installed.py'; consumer.write_text('safe')
            probe = root / 'probe.py'
            probe.write_text('#!' + sys.executable + '\nraise SystemExit(0)\n')
            probe.chmod(0o700)
            spec = json.dumps({'path':str(probe),'sha256':hashlib.sha256(probe.read_bytes()).hexdigest(),'args':[]})
            p = subprocess.run([sys.executable,str(CLI),'repair-verify','--repo',str(repo),'--repair','f'*40,'--target','refs/heads/main','--source','runtime.py','--consumer',str(consumer),'--regression-json',spec,'--probe-json',spec,'--db',str(db)],env={**os.environ,'PATH':str(repo)},capture_output=True,text=True,timeout=15)
            self.assertEqual(p.returncode,1,p.stderr)
            report=json.loads(p.stdout)
            self.assertEqual(report['status'],'OPEN')
            self.assertIn('recover_git_evidence',report['next_actions'])
            self.assertEqual(report['checks']['regression']['exit_code'],0)
            self.assertEqual(report['checks']['operational']['exit_code'],0)
            self.assertIn('receipt',report)

    def test_runpy_ledger_command_does_not_require_sibling_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'ledger.db'
            script='import runpy,sys; sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")'
            p=subprocess.run([sys.executable,'-I','-c',script,str(CLI),'ledger-append','--db',str(db),'--event-type','PORTABILITY','--payload','verified'],capture_output=True,text=True,timeout=15)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(db.is_file())

if __name__=='__main__': unittest.main()
