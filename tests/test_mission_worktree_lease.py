import json,os,pathlib,subprocess,sys,tempfile,time,unittest
CLI=pathlib.Path(os.environ.get('APEX_WORKTREE_CLI',pathlib.Path(__file__).resolve().parents[1]/'skills/apex-orchestration-continuity/scripts/run.py'))
def sha(p):
 import hashlib
 return hashlib.sha256(p.read_bytes()).hexdigest()
class WorktreeLeaseTests(unittest.TestCase):
 def test_independent_ledgers_cannot_repeat_one_worktree_action(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=pathlib.Path(tmp).resolve(); work=root/'work'; work.mkdir()
   artifact=work/'artifact.txt'; artifact.write_text('broken\n')
   def script(name,body):
    p=root/name;p.write_text('#!/bin/sh\nset -eu\n'+body+'\n');p.chmod(0o700)
    return {'path':str(p),'sha256':sha(p),'args':[]}
   check=script('check','grep -qx fixed artifact.txt')
   action=script('action','printf "once\\n" >> calls; while test ! -f release; do sleep 0.05; done; printf "fixed\\n" > artifact.txt')
   plan=root/'plan.json';plan.write_text(json.dumps({'version':1,'mission_id':'shared-root','steps':[{'id':'repair','cwd':str(work),'artifact':'artifact.txt','check':check,'action':action,'timeout_seconds':20}]}))
   def command(db):
    return [sys.executable,str(CLI),'mission-run','--db',str(root/db),'--plan',str(plan),'--plan-sha256',sha(plan)]
   first=subprocess.Popen(command('first.db'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   second=None
   try:
    limit=time.monotonic()+8
    while not (work/'calls').exists():
     self.assertIsNone(first.poll());self.assertLess(time.monotonic(),limit);time.sleep(.02)
    second=subprocess.Popen(command('second.db'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
     out,err=second.communicate(timeout=5)
    except subprocess.TimeoutExpired:
     self.fail('second supervisor entered same locked worktree instead of refusing duplicate action')
    self.assertEqual(second.returncode,1,err)
    self.assertEqual(json.loads(out)['steps'][0]['status'],'WORKTREE_BUSY')
    self.assertEqual((work/'calls').read_text(),'once\n')
   finally:
    (work/'release').touch()
    for proc in (first,second):
     if proc is not None:
      try: proc.communicate(timeout=12)
      except subprocess.TimeoutExpired: proc.kill();proc.communicate()
   self.assertEqual(first.returncode,0)
   self.assertEqual(artifact.read_text(),'fixed\n')
   again=subprocess.run(command('second.db'),capture_output=True,text=True,timeout=10)
   self.assertEqual(again.returncode,1,again.stderr)
   self.assertEqual(json.loads(again.stdout)['steps'][0]['status'],'ALREADY_SATISFIED')
   self.assertEqual((work/'calls').read_text(),'once\n')
if __name__=='__main__':unittest.main()
