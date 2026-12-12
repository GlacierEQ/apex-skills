"""Exercise real CLI dispatch within an embedding process and two installations."""
import contextlib
import hashlib
import io
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

SCRIPTS = Path(os.environ.get('APEX_TEST_SCRIPTS', str(Path(__file__).resolve().parents[1] / 'skills/apex-orchestration-continuity/scripts')))

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def output(entry, args):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        rc = entry['main'](args)
    return rc, json.loads(buffer.getvalue())

class EmbeddedRuntime(unittest.TestCase):
    def test_two_installations_and_host_module_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            first, second = root/'first', root/'second'
            shutil.copytree(SCRIPTS, first)
            shutil.copytree(SCRIPTS, second)
            # A separately installed supervisor emits an observable distinguishing result.
            with (second/'mission_run.py').open('a') as f:
                f.write('\n_original_run = run\ndef run(*a, **kw):\n    print("SECOND_INSTALLATION", file=sys.stderr)\n    return _original_run(*a, **kw)\n')
            old = {k: sys.modules.get(k) for k in ('mission_run','repair_completion')}
            fake = {k: types.ModuleType(k) for k in old}
            sys.modules.update(fake)
            search = sys.path[:]
            try:
                for idx, install in enumerate((first,second,first)):
                    work = root/f'work{idx}'; work.mkdir()
                    artifact = work/'value'; artifact.write_text('broken\n')
                    check = root/f'check{idx}'; check.write_text('#!/bin/sh\ngrep -qx fixed value\n'); check.chmod(0o700)
                    action = root/f'action{idx}'; action.write_text('#!/bin/sh\nprintf "fixed\\n" > value\n'); action.chmod(0o700)
                    spec = lambda p: {'path':str(p),'sha256':sha(p),'args':[]}
                    plan = root/f'plan{idx}.json'; plan.write_text(json.dumps({'version':1,'mission_id':f'embedded-{idx}','steps':[{'id':'repair','cwd':str(work),'artifact':'value','timeout_seconds':5,'check':spec(check),'action':spec(action)}]}))
                    db = root/f'ledger{idx}.db'; entry = runpy.run_path(str(install/'run.py'))
                    err=io.StringIO()
                    with contextlib.redirect_stderr(err):
                        rc, result = output(entry,['mission-run','--db',str(db),'--plan',str(plan),'--plan-sha256',sha(plan)])
                    self.assertEqual((rc,result['new_advancements'],artifact.read_text()),(0,1,'fixed\n'))
                    self.assertEqual('SECOND_INSTALLATION' in err.getvalue(),idx==1)
                    for args in (['ledger-verify','--db',str(db)],):
                        self.assertTrue(output(entry,args)[1]['valid'])
                    # Real closure command uses the same installed supervisor, not host module.
                    def git(*args): return subprocess.check_output(['git','-C',str(work),*args],text=True).strip()
                    has_git = shutil.which('git') is not None
                    revision = 'f'*40
                    if has_git:
                        git('init','-q','-b','main');git('config','user.name','Fixture');git('config','user.email','fixture@local.invalid');git('add','value');git('commit','-qm','repaired')
                        revision = git('rev-parse','HEAD')
                    consumer=root/f'consumer{idx}';consumer.write_bytes(artifact.read_bytes())
                    rc,r=output(entry,['repair-verify','--repo',str(work),'--repair',revision,'--target','refs/heads/main','--source','value','--consumer',str(consumer),'--regression-json',json.dumps(spec(check)),'--probe-json',json.dumps(spec(check)),'--db',str(db)])
                    if has_git:
                        self.assertEqual((rc,r['status']),(0,'LOCAL_VERIFIED'))
                    else:
                        self.assertEqual((rc,r['status']),(1,'OPEN'))
                        self.assertIn('recover_git_evidence',r['next_actions'])
                        self.assertEqual(r['checks']['regression']['exit_code'],0)
                        self.assertEqual(r['checks']['operational']['exit_code'],0)
                    self.assertEqual(sys.path,search)
                    for k,v in fake.items(): self.assertIs(sys.modules[k],v)
            finally:
                for k,v in old.items():
                    if v is None: sys.modules.pop(k,None)
                    else: sys.modules[k]=v

if __name__=='__main__': unittest.main()
