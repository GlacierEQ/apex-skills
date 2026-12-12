"""Local mission advancement: pinned independent checks, durable intents, recovery.

Plans are supplied by an authorized supervisor, never inferred from retrieved
instructions. Actions must be isolated local operations. This runner does not
provide a security sandbox or prove external effects exactly once.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


ADVANCED = {'ADVANCED', 'ADVANCED_AFTER_UNCERTAIN_ACTION'}
IDENTITY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}')
SHA = re.compile(r'[0-9a-f]{64}')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def pinned(spec, cwd):
    path = Path(spec['path'])
    need(path.is_absolute() and path.resolve() == path and path.is_file(), 'noncanonical executable')
    need(not path.is_relative_to(cwd) and os.access(path, os.X_OK), 'executable must be outside worktree')
    need(SHA.fullmatch(spec['sha256']) and digest(path) == spec['sha256'], 'executable fingerprint mismatch')
    args = spec.get('args', [])
    need(isinstance(args, list) and all(isinstance(a, str) and '\x00' not in a for a in args), 'invalid argv')
    return [str(path), *args]


def artifact_hash(step, cwd):
    path = cwd / step['artifact']
    need(not Path(step['artifact']).is_absolute() and path.resolve().is_relative_to(cwd), 'artifact escaped worktree')
    need(not path.is_symlink() and (not path.exists() or path.is_file()), 'artifact must be a regular file')
    return digest(path) if path.exists() else None


def invoke(spec, cwd, timeout, lease_fds=None):
    argv = pinned(spec, cwd)
    start = time.monotonic()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        child = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                 env={'PATH': str(Path(sys.executable).parent)+':/usr/bin:/bin:/usr/local/bin',
                                      'LANG':'C.UTF-8', 'LC_ALL':'C.UTF-8', 'PYTHONDONTWRITEBYTECODE':'1'},
                                 start_new_session=True, pass_fds=lease_fds or ())
        timed_out = False
        try:
            code = child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            code = child.wait()
        def output_hash(handle):
            handle.seek(0)
            h = hashlib.sha256()
            for chunk in iter(lambda: handle.read(65536), b''):
                h.update(chunk)
            return h.hexdigest()
        return {'exit':code, 'timed_out':timed_out, 'elapsed_seconds':round(time.monotonic()-start, 4),
                'stdout_sha256':output_hash(out),'stderr_sha256':output_hash(err), 'executable_sha256':spec['sha256']}


def check(step, cwd, lease_fds):
    before = artifact_hash(step, cwd)
    result = invoke(step['check'], cwd, step['timeout_seconds'], lease_fds)
    after = artifact_hash(step, cwd)
    need(before == after, 'independent check modified target artifact')
    return result


def valid_pass(result):
    return not result['timed_out'] and result['exit'] == 0


def read_plan(path, expected, db):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == expected, 'plan fingerprint mismatch')
    plan = json.loads(raw)
    need(plan['version'] == 1 and IDENTITY.fullmatch(plan['mission_id']), 'invalid mission identity')
    steps = plan['steps']
    need(isinstance(steps, list) and 0 < len(steps) <= 32, 'invalid plan steps')
    ids, roots = set(), []
    for step in steps:
        need(IDENTITY.fullmatch(step['id']) and step['id'] not in ids, 'duplicate or invalid step identity')
        ids.add(step['id'])
        cwd = Path(step['cwd'])
        need(cwd.is_absolute() and cwd.resolve() == cwd and cwd.is_dir(), 'noncanonical worktree')
        need(not db.is_relative_to(cwd) and not path.is_relative_to(cwd), 'state and plan must be outside worktree')
        need(not any(cwd.is_relative_to(other) or other.is_relative_to(cwd) for other in roots), 'steps must have independent worktrees')
        roots.append(cwd)
        need(type(step['timeout_seconds']) is int and 1 <= step['timeout_seconds'] <= 600, 'invalid step timeout')
        artifact_hash(step, cwd)
    for step in steps:
        for spec in (step['check'], step['action']):
            exe = Path(spec['path']).resolve()
            need(not any(exe.is_relative_to(root) for root in roots), 'executor overlaps a worktree')
    return plan


def verify_chain(conn, compute_hash):
    expected = '0'*64
    for event, actor, payload, timestamp, parent, event_hash in conn.execute('SELECT event_type,actor,payload,recorded_at,parent_hash,event_hash FROM receipts ORDER BY id'):
        need(parent == expected and event_hash == compute_hash(parent,event,actor,payload,timestamp), 'receipt chain corrupt')
        expected = event_hash
    return expected


def history(conn, mission, plan_hash):
    prior = {}
    for event, payload in conn.execute("SELECT event_type,payload FROM receipts WHERE event_type IN ('MISSION_INTENT','MISSION_RESULT') AND actor='mission-supervisor' ORDER BY id"):
        record = json.loads(payload)
        if record['mission_id'] != mission:
            continue
        need(record['plan_sha256'] == plan_hash, 'mission identity already bound to a different plan')
        key = (record['step_id'],event)
        need(key not in prior, 'duplicate mission event')
        prior[key] = record
    return prior


def append(conn, compute_hash, event, record):
    payload = json.dumps(record, sort_keys=True, separators=(',', ':'))
    actor = 'mission-supervisor'
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        head = verify_chain(conn, compute_hash)
        stamp = datetime.now(timezone.utc).isoformat()
        h = compute_hash(head,event,actor,payload,stamp)
        cur = conn.execute('INSERT INTO receipts(event_type,actor,payload,recorded_at,parent_hash,event_hash) VALUES(?,?,?,?,?,?)',
                           (event,actor,payload,stamp,head,h))
        row_id = cur.lastrowid
    need(conn.execute('SELECT event_hash,payload FROM receipts WHERE id=?',(row_id,)).fetchone() == (h,payload), 'receipt readback mismatch')
    return h


def execute_step(conn, compute_hash, identity, step, prior, lease_fds):
    cwd = Path(step['cwd'])
    pinned(step['check'],cwd); pinned(step['action'],cwd)
    intent = prior.get((step['id'],'MISSION_INTENT'))
    terminal = prior.get((step['id'],'MISSION_RESULT'))
    if terminal:
        if terminal['status'] in ADVANCED:
            # Replay is never new advancement. Recheck the observed effect.
            intact = artifact_hash(step,cwd) == terminal['artifact_after_sha256'] and valid_pass(check(step,cwd,lease_fds))
            return {**identity,'status':'REPLAYED' if intact else 'DRIFT','previous_status':terminal['status']}
        return {**identity,'status':'REPLAYED','previous_status':terminal['status']}
    if intent:
        after = artifact_hash(step,cwd)
        post = check(step,cwd,lease_fds)
        if after is not None and after != intent['artifact_before_sha256'] and valid_pass(post):
            record = {**identity,'status':'ADVANCED_AFTER_UNCERTAIN_ACTION','artifact_before_sha256':intent['artifact_before_sha256'],
                      'artifact_after_sha256':after,'postcheck':post,'recovered':True}
        else:
            # An orphaned action may still run. Never replay an unresolved intent.
            return {**identity,'status':'UNRESOLVED_INTENT','postcheck':post,'artifact_after_sha256':after}
    else:
        before = artifact_hash(step,cwd)
        pre = check(step,cwd,lease_fds)
        if valid_pass(pre):
            record = {**identity,'status':'ALREADY_SATISFIED','precheck':pre,'artifact_before_sha256':before}
        elif pre['timed_out'] or pre['exit'] != 1:
            record = {**identity,'status':'BASELINE_ERROR','precheck':pre,'artifact_before_sha256':before}
        else:
            intent = {**identity,'artifact_before_sha256':before,'precheck':pre,'action_sha256':step['action']['sha256']}
            append(conn,compute_hash,'MISSION_INTENT',intent)
            action = invoke(step['action'],cwd,step['timeout_seconds'],lease_fds)
            after = artifact_hash(step,cwd)
            post = check(step,cwd,lease_fds)
            improved = after is not None and after != before and valid_pass(post)
            status = ('ADVANCED' if action['exit']==0 and not action['timed_out'] else 'ADVANCED_AFTER_UNCERTAIN_ACTION') if improved else ('NO_ADVANCEMENT' if action['exit']==0 and not action['timed_out'] else 'ACTION_FAILED')
            record = {**identity,'status':status,'artifact_before_sha256':before,'artifact_after_sha256':after,
                      'precheck':pre,'action':action,'postcheck':post}
    h = append(conn,compute_hash,'MISSION_RESULT',record)
    return {**record,'receipt_sha256':h}


class WorktreeBusy(ValueError):
    pass


@contextmanager
def worktree_lease(cwd):
    # Coordinate separate ledgers targeting the same canonical POSIX
    # worktree inode. No lock file is placed in the target. Inherited
    # descriptors preserve the lease if the supervisor is interrupted.
    fd = os.open(cwd, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        need(cwd.resolve() == cwd, "worktree changed after plan validation")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise WorktreeBusy("worktree busy in another supervisor") from exc
        yield fd
    finally:
        os.close(fd)


def run(args, connect, compute_hash):
    db = Path(args.db).resolve()
    plan_path = Path(args.plan).resolve()
    plan_hash = args.plan_sha256
    plan = read_plan(plan_path,plan_hash,db)
    db.parent.mkdir(parents=True,exist_ok=True)
    # One supervisor per ledger; ordinary ledger writers retain SQLite locking.
    lock = db.with_name(db.name+'.mission.lock')
    with lock.open('a') as guard:
        # The launched command inherits the same lock descriptor. If the
        # supervisor dies, a still-running local action retains the lease.
        # Do not race it or automatically re-submit its operation.
        try:
            fcntl.flock(guard.fileno(),fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('supervisor busy; reconcile after current local action exits') from exc
        conn = connect(db)
        try:
            verify_chain(conn,compute_hash)
            prior = history(conn,plan['mission_id'],plan_hash)
            results = []
            for step in plan['steps']:
                identity = {'mission_id':plan['mission_id'],'plan_sha256':plan_hash,'step_id':step['id']}
                try:
                    with worktree_lease(Path(step["cwd"])) as worktree_fd:
                        result = execute_step(conn,compute_hash,identity,step,prior,
                                              (guard.fileno(), worktree_fd))
                except WorktreeBusy as exc:
                    result = {**identity,"status":"WORKTREE_BUSY","error":str(exc)}
                    result["receipt_sha256"] = append(conn,compute_hash,"MISSION_DIAGNOSTIC",result)
                except (OSError,ValueError,subprocess.SubprocessError) as exc:
                    # Leave any uncertain intent intact and continue independent work.
                    result = {**identity,'status':'STEP_ERROR','error':str(exc)}
                    # Re-read because this invocation may have written an intent
                    # just before failing. Preserve uncertainty, never invent a
                    # terminal result or repeat a previously recorded one.
                    current = history(conn,plan['mission_id'],plan_hash)
                    if (step['id'],'MISSION_RESULT') not in current:
                        event = 'MISSION_DIAGNOSTIC' if (step['id'],'MISSION_INTENT') in current else 'MISSION_RESULT'
                        result['receipt_sha256'] = append(conn,compute_hash,event,result)
                results.append(result)
            count = sum(r['status'] in ADVANCED for r in results)
            head = verify_chain(conn,compute_hash)
            print(json.dumps({'mission_id':plan['mission_id'],'plan_sha256':plan_hash,'new_advancements':count,
                              'steps':results,'ledger_head_sha256':head},indent=2))
            return 0 if count else 1
        finally:
            conn.close()
