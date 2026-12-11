import json,os,pathlib,sqlite3,subprocess,sys,tempfile,time,unittest
SCRIPT=pathlib.Path(os.environ.get('APEX_COLD_CLI', pathlib.Path(__file__).resolve().parents[1]/'skills/apex-orchestration-continuity/scripts/run.py')).resolve()
class ColdStartTests(unittest.TestCase):
 def test_transient_wal_upgrade_contention(self):
  # A real independent connection holds the rollback-journal writer lock
  # past SQLite's default five-second timeout, then releases it.
  with tempfile.TemporaryDirectory() as tmp:
   db=pathlib.Path(tmp)/'locked.db'
   holder=sqlite3.connect(db)
   holder.execute('create table sentinel(value)')
   holder.commit()
   holder.execute('begin immediate')
   holder.execute('insert into sentinel values(1)')
   child=subprocess.Popen([sys.executable,str(SCRIPT),'ledger-append','--db',str(db),'--event-type','COLD','--payload','once'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   try:
    time.sleep(6.2)
    holder.commit()
    out,err=child.communicate(timeout=15)
    self.assertEqual(child.returncode,0,err)
    self.assertEqual(json.loads(out)['status'],'APPENDED')
    with sqlite3.connect(db) as c:
     self.assertEqual(c.execute('select payload from receipts').fetchall(),[('once',)])
   finally:
    holder.close()
    if child.poll() is None: child.kill()
    child.communicate()

 def test_cold_mixed_writers(self):
  with tempfile.TemporaryDirectory() as tmp:
   for wave in range(12):
    db=pathlib.Path(tmp)/f'cold-{wave}.db'
    # All processes wait on one gate before entering the actual CLI.
    gate=pathlib.Path(tmp)/f'go-{wave}'
    wrapper='import pathlib,sys,time,runpy; p=pathlib.Path(sys.argv.pop(1)); deadline=time.monotonic()+10;\nwhile not p.exists():\n if time.monotonic()>deadline: raise TimeoutError("start gate")\n time.sleep(.002)\nscript=sys.argv.pop(1);sys.argv[0]=script;runpy.run_path(script,run_name="__main__")'
    children=[]
    try:
     for i in range(12):
      argv=['ledger-project' if i%2 else 'ledger-append','--db',str(db),'--event-type','COLD','--actor','test','--payload',str(i)]
      if i%2: argv.extend(['--projection-key',f'case-{i}'])
      children.append(subprocess.Popen([sys.executable,'-c',wrapper,str(gate),str(SCRIPT),*argv],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
     gate.touch()
     errors=[]
     for i,child in enumerate(children):
      out,err=child.communicate(timeout=25)
      if child.returncode: errors.append((i,child.returncode,err))
      else: self.assertEqual(json.loads(out)['status'],'APPENDED')
     self.assertFalse(errors,f'wave {wave}: {errors}')
     result=subprocess.run([sys.executable,str(SCRIPT),'ledger-verify','--db',str(db)],check=True,capture_output=True,text=True,timeout=20)
     self.assertEqual(json.loads(result.stdout)['count'],12)
     self.assertTrue(json.loads(result.stdout)['valid'])
     with sqlite3.connect(db) as c:
      self.assertEqual(c.execute('pragma journal_mode').fetchone()[0],'wal')
      self.assertEqual(c.execute('select count(*) from receipt_projections').fetchone()[0],6)
    finally:
     for child in children:
      if child.poll() is None: child.kill()
      child.communicate()
if __name__=='__main__':unittest.main()
