#!/usr/bin/env python3
"""Plant one fault at a time in a COPY of the repo and see that the tests go red.

usage: python3 -I tools/mutate.py MUTANTS.json [-j N] [--timeout S] [--only TEXT] -- COMMAND...

MUTANTS.json (a one-off list: keep it in the scratchpad, never commit it):
  [{"name": "no lock", "file": "tools/x.sh", "old": "flock -n 9", "new": "true", "env": {"ONLY": "c_lock"}}]
COMMAND runs with the copy as its directory, e.g.  -- bash tools/test_param_watch.sh   (ignored files such as .venv are not copied:
give an absolute interpreter path). Every name may carry "env" to run fewer cases; a case name that does not exist shows as SURVIVED.

Each result: caught | SURVIVED | NOT APPLIED (the text is not there exactly once) | BROKEN (bash -n or compile fails: nothing was tested)
| TIMEOUT. A caught line ends with the first failure line and the last error line of the output, else its last line: read it. A file that is neither .sh nor .py is not parsed, so a fault that only
breaks its syntax reads as caught there. The unmutated copy must pass first, with each env used. Every run gets its own TMPDIR, removed with the work directory, and
ssh, scp and rsync stubs that fail: no mutant reaches the Odroid. Whatever a run leaves behind is killed and counted
(its descendants, its process group, and any process that names its directory or works in it).
-j 1 by default (at most 4: a suite with timing cases can go red from load alone), background priority. COMMAND gets JOBS=4 (the cases a suite runs side by side) unless JOBS is set.
Exit 0 = every mutant caught, 1 = not, 2 = usage or a red baseline.
"""
import concurrent.futures as cf
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_WORKERS = 4
OUTER_MARGIN_S = 30
FAILURE = re.compile(r"(FAIL|ERROR)\b")
EXCEPTION = re.compile(r"[\w.]*(Error|Exception)\b")
TAIL_CHARS = 1500
STUBBED = ("ssh", "scp", "rsync")


def fail(msg):
    print(f"mutate: {msg}", file=sys.stderr)
    raise SystemExit(2)


def parse(argv):
    if "--" not in argv:
        fail("no -- COMMAND")
    cut = argv.index("--")
    head, command = argv[:cut], argv[cut + 1:]
    opts = {"-j": "1", "--timeout": "300", "--only": ""}
    rest = []
    i = 0
    while i < len(head):
        if head[i] in opts:
            if i + 1 == len(head):
                fail(f"{head[i]} needs a value")
            opts[head[i]] = head[i + 1]
            i += 2
        else:
            rest.append(head[i])
            i += 1
    if len(rest) != 1 or not command:
        fail("usage: mutate.py MUTANTS.json [-j N] [--timeout S] [--only TEXT] -- COMMAND...")
    if opts["-j"] not in [str(n) for n in range(1, MAX_WORKERS + 1)]:
        fail(f"-j must be 1 to {MAX_WORKERS}")
    if not opts["--timeout"].isdigit() or int(opts["--timeout"]) == 0:
        fail("--timeout must be whole seconds")
    return rest[0], command, int(opts["-j"]), int(opts["--timeout"]), opts["--only"]


def load(path, only):
    try:
        mutants = json.loads(Path(path).read_text())
    except (OSError, ValueError) as error:
        fail(f"cannot read {path}: {error}")
    if not isinstance(mutants, list):
        fail("the file must hold a list")
    for m in mutants:
        if not (isinstance(m, dict) and all(isinstance(m.get(k), str) for k in ("name", "file", "old", "new"))):
            fail(f"each mutant needs the strings name, file, old, new: {m}")
        if Path(m["file"]).is_absolute() or ".." in Path(m["file"]).parts:
            fail(f"file must be a path inside the repo: {m['file']}")
        if not all(isinstance(v, str) for v in m.get("env", {}).values()):
            fail(f"env values must be strings: {m['name']}")
    mutants = [m for m in mutants if only in m["name"]]
    if not mutants:
        fail("no mutant to run")
    return mutants


def repo_files():
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode:
        fail("run it inside a git repository")
    root = Path(top.stdout.strip())
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
                            capture_output=True, check=True).stdout.decode()
    return root, [f for f in listed.split("\0") if f]


def copy_tree(root, files, dest):
    for name in files:
        source = root / name
        if not (source.is_file() or source.is_symlink()):
            continue
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)


def apply(tree, mutant):
    """None when the fault is in place and the file still parses, else the verdict."""
    path = tree / mutant["file"]
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(tree.resolve()):
        return "NOT APPLIED"
    text = path.read_text()
    if text.count(mutant["old"]) != 1 or mutant["old"] == mutant["new"]:
        return "NOT APPLIED"
    changed = text.replace(mutant["old"], mutant["new"])
    path.write_text(changed)
    if path.suffix == ".sh" and subprocess.run(["bash", "-n", str(path)], capture_output=True).returncode:
        return "BROKEN"
    if path.suffix == ".py":
        try:
            compile(changed, str(path), "exec")
        except SyntaxError:
            return "BROKEN"
    return None


def processes():
    """(pid, parent, process group, command) of everything that runs"""
    out = subprocess.run(["ps", "-ww", "-eo", "pid=,ppid=,pgid=,command="], capture_output=True, text=True).stdout
    rows = [line.split(None, 3) for line in out.splitlines()]
    return [(int(r[0]), int(r[1]), int(r[2]), r[3] if len(r) > 3 else "") for r in rows]


def descendants(rows, top):
    found, grew = {top}, True
    while grew:
        more = {row[0] for row in rows if row[1] in found} - found
        found |= more
        grew = bool(more)
    return found - {top}


def working_in(directory):
    """pids whose current directory is below it: `timeout x &` has its own process group and need not name the directory"""
    if not shutil.which("lsof"):
        return set()
    out = subprocess.run(["lsof", "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fpn"], capture_output=True, text=True).stdout
    found, pid = set(), None
    for line in out.splitlines():
        if line[0] == "p":
            pid = int(line[1:])
        elif line[0] == "n" and (line[1:] + os.sep).startswith(directory):
            found.add(pid)
    return found


def send(pids, sig):
    for pid in pids:
        try:
            os.kill(pid, sig)
        except (ProcessLookupError, PermissionError):
            pass


def kill_run(proc, mark):
    """Stop, then kill, what the run started: its descendants, its process group (a child whose parent has gone keeps it), and
    anything naming its directory or working in it."""
    rows = processes()
    pids = descendants(rows, proc.pid) | {pid for pid, _, group, cmd in rows if group == proc.pid or mark in cmd}
    pids |= working_in(mark)
    pids -= {os.getpid(), proc.pid}
    send(pids, signal.SIGSTOP)
    send(pids, signal.SIGKILL)
    if proc.returncode is None:
        send([proc.pid], signal.SIGKILL)
    return len(pids)


def run(command, tree, box, env, timeout):
    """(exit code or None on timeout, leftovers killed, the output)"""
    tmp = box / "tmp"
    tmp.mkdir(exist_ok=True)
    full = dict(os.environ, **env)
    full.update(PATH=f"{box.parent / 'stub'}{os.pathsep}{os.environ['PATH']}", TMPDIR=str(tmp), MUTATE_STUB_LOG=str(box / "stubbed"))
    full.setdefault("JOBS", "4")
    low = ["taskpolicy", "-b"] if shutil.which("taskpolicy") else []
    # an outer bound that still holds when this script itself is killed
    if shutil.which("timeout"):
        low += ["timeout", "-k", "10", str(timeout + OUTER_MARGIN_S)]
    log = box / "output"
    with log.open("wb") as out:
        proc = subprocess.Popen(low + command, cwd=tree, env=full, stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                                start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            code = None
        # a clean run has nothing left to kill
        left = kill_run(proc, str(box) + os.sep)
        proc.wait()
    return code, left, log.read_text(errors="replace")


def one(index, mutant, context):
    root, files, work, command, timeout = context
    box = work / f"m{index}"
    tree = box / "tree"
    copy_tree(root, files, tree)
    verdict = apply(tree, mutant)
    notes = []
    if verdict is None:
        code, left, output = run(command, tree, box, mutant.get("env", {}), timeout)
        verdict = "TIMEOUT" if code is None else "SURVIVED" if code == 0 else "caught"
        if verdict == "caught":
            said = [line.strip() for line in output.splitlines() if line.strip()]
            why = [line for line in said if FAILURE.match(line)][:1] + [line for line in said if EXCEPTION.match(line)][-1:]
            notes.append(f"exit {code}: " + " / ".join(line[:160] for line in why or said[-1:] or ["no output"]))
        if left:
            notes.append(f"{left} processes left behind, killed")
        if (box / "stubbed").exists():
            notes.append("tried to reach another host")
    shutil.rmtree(box, ignore_errors=True)
    return verdict, mutant["name"], "; ".join(notes)


def baseline(mutants, context):
    root, files, work, command, timeout = context
    envs = {json.dumps(m.get("env", {}), sort_keys=True) for m in mutants}
    for index, env in enumerate(sorted(envs)):
        box = work / f"base{index}"
        tree = box / "tree"
        copy_tree(root, files, tree)
        code, _, output = run(command, tree, box, json.loads(env), timeout)
        if code != 0:
            fail(f"the command fails on the unchanged copy (env {env}, exit {code}), so a red mutant would prove nothing:\n{output[-TAIL_CHARS:]}")
        shutil.rmtree(box, ignore_errors=True)


def make_stubs(work):
    stub = work / "stub"
    stub.mkdir()
    for name in STUBBED:
        path = stub / name
        path.write_text('#!/bin/sh\necho "$0 $*" >>"$MUTATE_STUB_LOG"\nexit 255\n')
        path.chmod(0o755)


def main(argv):
    mutants_file, command, workers, timeout, only = parse(argv)
    mutants = load(mutants_file, only)
    root, files = repo_files()
    os.nice(19 - min(os.nice(0), 19))
    work = Path(tempfile.mkdtemp(prefix="mutate.")).resolve()

    def interrupted(*_):
        rows = processes()
        mine = descendants(rows, os.getpid()) | {row[0] for row in rows if str(work) + os.sep in row[3]} | working_in(str(work) + os.sep)
        mine.discard(os.getpid())
        send(mine, signal.SIGSTOP)
        send(mine, signal.SIGKILL)
        shutil.rmtree(work, ignore_errors=True)
        os._exit(143)

    for stop in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(stop) != signal.SIG_IGN:  # started with nohup: a closed terminal is meant to change nothing
            signal.signal(stop, interrupted)
    try:
        make_stubs(work)
        context = (root, files, work, command, timeout)
        baseline(mutants, context)
        with cf.ThreadPoolExecutor(workers) as pool:
            results = []
            for verdict, name, note in pool.map(lambda pair: one(*pair, context), enumerate(mutants)):
                print(f"{verdict:<11} {name}" + (f"  [{note}]" if note else ""), flush=True)
                results.append(verdict)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    others = ", ".join(f"{results.count(v)} {v}" for v in ("SURVIVED", "NOT APPLIED", "BROKEN", "TIMEOUT") if v in results)
    print(f"{results.count('caught')} of {len(results)} caught" + (f"; {others}" if others else ""))
    return 0 if results.count("caught") == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
