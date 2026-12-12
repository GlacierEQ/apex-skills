#!/usr/bin/env python3
"""Actual subprocess/CLI output-limit controls; run from candidate checkout."""
import hashlib, json, pathlib, sqlite3, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path.cwd()
CLI=ROOT/'skills/apex-orchestration-continuity/scripts/run.py'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
# Child sets a real file-size limit: it may emit arbitrary output to pipes,
# but an unbounded regular-file capture fails at 64 KiB.
CHILD='''#!/usr/bin/env python3
import os,resource,time,sys
resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
for _ in range(64):
    os.write(1,b'A'*65536)
    os.write(2,b'B'*65536)
if len(sys.argv)>1:
    time.sleep(20)
else:
    with open('artifact','w') as f: f.write('fixed\\n')
'''
class OutputCapture(unittest.TestCase):
    def scenario(self, timeout):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d).resolve(); w=r/'work';w.mkdir();(w/'artifact').write_text('broken\n')
            def exe(name,body,args=()):
                p=r/name;p.write_text(body);p.chmod(0o700)
                return {'path':str(p),'sha256':sha(p),'args':list(args)}
            action=exe('action',CHILD,['timeout'] if timeout else [])
            check=exe('check','#!/bin/sh\ngrep -qx fixed artifact\n')
            plan=r/'plan.json';db=r/'db.sqlite'
            plan.write_text(json.dumps({'version':1,'mission_id':'bounded-output','steps':[{'id':'step','cwd':str(w),'artifact':'artifact','check':check,'action':action,'timeout_seconds':2 if timeout else 5}]}))
            cmd=[sys.executable,str(CLI),'mission-run','--db',str(db),'--plan',str(plan),'--plan-sha256',sha(plan)]
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=14)
            report=json.loads(result.stdout);step=report['steps'][0]
            self.assertIn('action',step,report)
            observed=step['action']
            self.assertEqual(observed['stdout_sha256'],hashlib.sha256(b'A'*(64*65536)).hexdigest(),step)
            self.assertEqual(observed['stderr_sha256'],hashlib.sha256(b'B'*(64*65536)).hexdigest(),step)
            self.assertEqual(observed['timed_out'],timeout,step)
            self.assertEqual(report['new_advancements'],0 if timeout else 1,report)
            self.assertEqual(result.returncode,1 if timeout else 0,report)
            self.assertEqual((w/'artifact').read_text(),'broken\n' if timeout else 'fixed\n')
            verify=subprocess.run([sys.executable,str(CLI),'ledger-verify','--db',str(db)],capture_output=True,text=True,check=True)
            self.assertTrue(json.loads(verify.stdout)['valid'])
            with sqlite3.connect(db) as c:self.assertEqual(c.execute('select count(*) from receipts').fetchone()[0],2)
    def test_real_file_size_limit_and_full_stream_hashes(self): self.scenario(False)
    def test_timeout_after_output_retains_full_hashes(self): self.scenario(True)
if __name__=='__main__': unittest.main(verbosity=2)
