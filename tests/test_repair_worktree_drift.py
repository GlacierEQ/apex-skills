import tempfile, subprocess, pathlib, json, hashlib, sys, unittest, shutil

@unittest.skipUnless(shutil.which("git"), "real Git integration requires Git")
class WorktreeDrift(unittest.TestCase):
    def test_hidden_initial_and_intercheck_drift(self):
        cli=pathlib.Path(__file__).resolve().parents[1]/'skills/apex-orchestration-continuity/scripts/run.py'
        def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
         r=pathlib.Path(d).resolve(); repo=r/'repo';repo.mkdir()
         def git(*a):return subprocess.check_output(['git','-C',str(repo),*a],text=True).strip()
         git('init','-q','-b','main');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid')
         src=repo/'runtime.py';src.write_text('safe\n');git('add','.');git('commit','-qm','repair');rev=git('rev-parse','HEAD')
         consumer=r/'installed.py';consumer.write_text('safe\n');git('update-index','--assume-unchanged','runtime.py')
         def executable(name,code):
          p=r/name;p.write_text('#!'+sys.executable+'\n'+code+'\n');p.chmod(0o700);return json.dumps({'path':str(p),'sha256':sha(p),'args':[]})
         noop=executable('noop','raise SystemExit(0)')
         def run(reg,probe):
          p=subprocess.run([sys.executable,str(cli),'repair-verify','--repo',str(repo),'--repair',rev,'--target','refs/heads/main','--source','runtime.py','--consumer',str(consumer),'--regression-json',reg,'--probe-json',probe,'--db',str(r/'ledger.db')],capture_output=True,text=True,timeout=30)
          try:return p.returncode,json.loads(p.stdout)
          except ValueError:raise RuntimeError(p.stderr)
         cases=[]
         src.write_text('unsafe\n');assert not git('status','--porcelain');rc,result=run(noop,noop);cases.append(('hidden initial drift',rc,result['status']))
         src.write_text('safe\n');reg=executable('mutate','from pathlib import Path; Path("runtime.py").write_text("unsafe\\n")');probe=executable('restore','from pathlib import Path; Path("runtime.py").write_text("safe\\n")');rc,result=run(reg,probe);cases.append(('hidden transient drift',rc,result['status']))
         rc,result=run(noop,noop);cases.append(('clean exact source',rc,result['status']))
         self.assertEqual([(c[1],c[2]) for c in cases],[(1,'OPEN'),(1,'OPEN'),(0,'LOCAL_VERIFIED')],cases)
