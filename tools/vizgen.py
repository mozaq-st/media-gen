"""Stills on Vizcom (app.vizcom.com) through the kit's own signed-in browser, driven by browser-harness.

  python tools/vizgen.py image <out.png> --prompt-file F [--aspect 9:16] [--mode Standard|Pro]
                                         [--resolution 1K|2K|4K] [--timeout S] [--recover] [--dry-run]
  python tools/vizgen.py video <out.mp4> --prompt-file F [--image ref.png] [--aspect Auto|9:16|16:9] [--model Fast|Pro]
                                         [--duration 5-15] [--audio on|off] [--cost N] [--timeout S] [--recover] [--dry-run]
  python tools/vizgen.py credits

A clip is paid (Fast 5 s = 55 credits) and runs in config vizcom.video_url (a file with an Animate block in Custom mode).
Without --audio the block keeps its current sound setting. Whether sound changes the price is not measured.

The Vizcom file to work in is config vizcom.file_url (a Workbench file with a blank image and a Modify block
connected to it). One job at a time, under the same lock and guard as Flow jobs (tools/flowguard.py).
A still costs credits (Standard 1K = 4), so a job that was submitted keeps <out>.task until it lands:
run it again with --recover instead of paying twice."""
import json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
if HERE not in sys.path: sys.path.insert(0, HERE)
import flowguard as FG
import flowgen as G
import provider

COST = {("Standard", "1K"): 4, ("Standard", "2K"): 24, ("Standard", "4K"): 32,
        ("Pro", "1K"): 30, ("Pro", "2K"): 30, ("Pro", "4K"): 60}


def die(msg): sys.exit(f'vizgen: {msg}')


def num(a, key, default):
    """An integer option, or a clear exit instead of a traceback."""
    try: return int(a.get(key) or default)
    except ValueError: die(f'--{key} must be a whole number, got {a[key]!r}')


def read_prompt(path):
    try:
        with open(path, encoding='utf-8') as f: return f.read().strip() or die('the prompt file is empty')
    except OSError as e: die(f'cannot read the prompt file ({e})')


def task_before(task):
    """The results that existed before a Vizcom job was submitted; refuses a task file left by Google Flow."""
    with open(task, encoding='utf-8') as f: t = json.load(f)
    if not (t.get('url') or '').startswith('https://app.vizcom.com/'):
        die(f'{task} is not a Vizcom job (it was submitted at {t.get("url")}): recover it with the Google Flow command')
    return t.get('before') or [], t.get('prompt'), t['url']


def config():
    try: return provider.load().get('vizcom') or {}
    except (OSError, ValueError) as e: die(f'settings unreadable ({e})')


def driver_code():
    guard = open(os.path.join(HERE, 'flowguard.py'), encoding='utf-8').read().split('def _guard_main')[0]
    return '\n'.join((guard, open(os.path.join(HERE, 'flow_bh.py'), encoding='utf-8').read(),
                      open(os.path.join(HERE, 'vizcom_bh.py'), encoding='utf-8').read()))


def run(expr, timeout_s):
    """Run one driver expression in the kit's browser and return the JSON it printed."""
    G.driver_code = driver_code  # flowgen's runner, with the Vizcom driver in place of Flow's
    rc, out, err = G.run_bh_raw(f'print("FLOWJOB " + json.dumps({expr}))', timeout_s, name='vizbg')
    line = next((l for l in reversed(out.splitlines()) if l.startswith('FLOWJOB ')), None)
    if rc is None: FG.guard_note_error(f'vizcom: timed out after {timeout_s}s'); die(f'timed out after {timeout_s}s')
    if rc or not line:
        why = G.bh_error(out, err)
        if 'generation failed' not in why and 'Usage guard' not in why: FG.guard_note_error(why)
        die(why)
    return json.loads(line[8:])


def credits_cmd():
    org = config().get('org_id') or die('config vizcom.org_id is missing')
    G.lock(120)
    try: c = run(f'vz_credits({org!r})', 120)
    finally: G.unlock()
    if not c: die('could not read the balance from Plans & billing')
    print(f"Vizcom credits: {c['left']} / {c['total']}")
    return c


def parse(args):
    a = {}; i = 0
    while i < len(args):
        k = args[i].lstrip('-').replace('-', '_')
        if k in ('dry_run', 'recover', 'ingredients'): a[k] = True; i += 1
        else:
            if i + 1 >= len(args): die(f'{args[i]} needs a value')
            if k == 'image': a.setdefault('image', []).append(args[i + 1])
            else: a[k] = args[i + 1]
            i += 2
    return a


def image(out, a):
    cfg = config(); url = cfg.get('file_url') or die('config vizcom.file_url is missing')
    mode = a.get('mode') or cfg.get('mode', 'Standard'); res = (a.get('resolution') or cfg.get('resolution', '1K')).upper()
    if (mode, res) not in COST: die(f'unknown mode/resolution {mode} {res}')
    task = out + '.task'; job = {'file_url': url, 'out': out, 'aspect': a.get('aspect', '9:16'), 'mode': mode, 'resolution': res,
                                 'task_file': os.path.abspath(task), 'timeout': num(a, 'timeout', 300)}
    refs = a.get('image') or []
    if refs:  # references go through Studio: no resolution choice there, priced by canvas size (2K measured Dec 28 2026)
        for r in refs:
            if not os.path.exists(r): die(f'missing input {r}')
        res = '2K'; job.update(aspect='canvas', refs=[os.path.abspath(r) for r in refs], resolution=res,
                               file_url=cfg.get('studio_url') or die('config vizcom.studio_url is missing'))
    if a.get('recover'):
        try: before, _, at = task_before(task)
        except (OSError, ValueError): die(f'{task} is missing or unreadable: nothing to recover')
        job.update(recover=True, before=before, file_url=at)  # where it was submitted: the file, or Studio when it had references
    else:
        if not a.get('prompt_file'): die('--prompt-file is required')
        job['prompt'] = read_prompt(a['prompt_file'])
        if os.path.exists(task): die(f'{task}: this still was submitted before and did not land: run with --recover')
    job['label'] = f'{mode} {res}'
    if a.get('dry_run'): print(json.dumps({**job, 'vizcom_credits': 0 if a.get('recover') else COST[(mode, res)]}, indent=1)); return
    return job


ASPECTS = ('Auto', '1:1', '21:9', '16:9', '4:3', '9:16', '3:4')
VIDEO_COST = {('Fast', 5): 55}  # measured from the balance, Dec 28 2026; other model/duration pairs need --cost N


def video(out, a):
    """Build one Animate-block clip job (paid: the caller confirms the cost with the user first)."""
    cfg = config(); url = cfg.get('video_url') or die('config vizcom.video_url is missing')
    model = a.get('model', 'Fast'); secs = num(a, 'duration', 5); task = out + '.task'
    if not 5 <= secs <= 15: die('duration must be 5-15 seconds')
    if model not in ('Fast', 'Pro'): die(f'unknown Vizcom model {model!r}: Fast or Pro')
    if a.get('aspect', 'Auto') not in ASPECTS: die(f"unknown aspect {a['aspect']!r}: one of {', '.join(ASPECTS)}")
    if a.get('end_image'): die('Vizcom clips take reference images only: there is no end frame')
    if a.get('audio') not in (None, 'on', 'off'): die(f"--audio must be on or off, got {a['audio']!r}")
    audio = {'on': True, 'off': False}.get(a.get('audio'))
    cost = num(a, 'cost', 0) or VIDEO_COST.get((model, secs))
    if cost is None and not a.get('recover'): die(f'no known price for {model} {secs}s: read it in the Animate block and pass --cost N')
    refs = a.get('image') or []
    for r in refs:
        if not os.path.exists(r): die(f'missing input {r}')
    job = {'fn': 'vz_video', 'kind': 'video', 'file_url': url, 'out': out, 'aspect': a.get('aspect', 'Auto'),
           'model': model, 'duration': secs, 'audio': audio, 'cost': cost, 'refs': [os.path.abspath(r) for r in refs],
           'task_file': os.path.abspath(task), 'timeout': num(a, 'timeout', 900), 'label': f'{model} {secs}s' + ('' if audio is None else f" sound {a['audio']}")}
    if a.get('recover'):
        try: before, prompt, _ = task_before(task)
        except (OSError, ValueError): die(f'{task} is missing or unreadable: nothing to recover')
        job.update(recover=True, before=before, prompt=prompt)
    else:
        if not a.get('prompt_file'): die('--prompt-file is required')
        job['prompt'] = read_prompt(a['prompt_file'])
        if os.path.exists(task): die(f'{task}: this clip was submitted before and did not land: run with --recover')
    if a.get('dry_run'): print(json.dumps({**job, 'vizcom_credits': 0 if a.get('recover') else cost}, indent=1)); return
    return job


def make(out, job):
    """Run a built job under the guard and lock, move the result to `out`, and write its record."""
    if not job.get('recover'):
        b = FG.guard_blocked()
        if b: die(b['why'] + ' (nothing submitted)')
    stamp = lambda: os.path.getmtime(out) if os.path.exists(out) else None
    was = stamp(); G.lock(job['timeout'] + 120); tmp = tempfile.mkdtemp(prefix='vizgen_')
    try:
        if not job.get('recover'):  # the same job may have run while this one waited for the lock: never pay for it twice
            if os.path.exists(out + '.task'): die(f'{out}.task: this job was submitted before and did not land: run with --recover')
            if stamp() != was: die(f'{out} was made by another job while this one waited: nothing submitted')
        job['save_as'] = os.path.join(tmp, 'result.png')
        res = run(f"{job.get('fn', 'vz_job')}(json.loads({json.dumps(json.dumps(job))}))", job['timeout'] + 180)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        G.shutil.move(res['file'], out)
        cost = 0 if job.get('recover') else job.get('cost', COST.get((job.get('mode'), job.get('resolution'))))
        with open(out + '.vizcom.json', 'w', encoding='utf-8') as f:
            json.dump({'kind': job.get('kind', 'image'), 'key': res['key'], 'secs': res['secs'], 'label': job['label'],
                       'aspect': job['aspect'], 'vizcom_credits': cost, 'file_url': res['file_url'],
                       **({'sound': res['sound']} if 'sound' in res else {})}, f)
        if os.path.exists(out + '.task'): os.remove(out + '.task')
        print(f"ok {out}  ({job['label']}, {res['secs']}s in Vizcom, {cost} credits)")
        if 'sound' in res: print(f"sound track: {'yes' if res['sound'] else 'no'}" + (' (sound was asked for, but Vizcom returned a silent clip)' if job.get('audio') and not res['sound'] else ''))
    finally:
        G.unlock(); G.shutil.rmtree(tmp, ignore_errors=True)


def main():
    args = sys.argv[1:]
    if args[:1] == ['credits']: credits_cmd(); return
    if args[:1] == ['images'] and len(args) > 1: images(args[1], '--dry-run' in args); return
    if len(args) < 2 or args[0] not in ('image', 'video'): print(__doc__); sys.exit(2)
    job = (video if args[0] == 'video' else image)(args[1], parse(args[2:]))
    if job: make(args[1], job)


def images(jobfile, dry):
    """A batch file ({"jobs": [{"out", "prompt_file", "aspect", "resolution", "mode", "images"}]}): one still after another.
    The first failure stops the batch: what stopped one paid job would stop the next, or it left a job to recover."""
    with open(jobfile, encoding='utf-8') as f: jobs = json.load(f).get('jobs') or []
    for n, j in enumerate(jobs):
        if os.path.exists(j['out']): print(f"skip {j['out']} (already there)"); continue
        a = {'prompt_file': j['prompt_file'], 'aspect': j.get('aspect', '9:16'), 'resolution': j.get('resolution'),
             'mode': j.get('mode'), 'image': j.get('images') or [], 'dry_run': dry}
        try:
            job = image(j['out'], {k: v for k, v in a.items() if v})
            if job: make(j['out'], job)
        except SystemExit as e: die(f"stopped at {j['out']} ({e}); {len(jobs) - n - 1} not submitted")


if __name__ == '__main__':
    main()
