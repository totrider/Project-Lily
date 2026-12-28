"""Skips drawing that would give the same pictures as last time.
A draw notes every project file it reads (record(), switched on by the LILY_DEPS environment variable); while those files,
and what it wrote, are unchanged, it is not run again.
Usage (her own frames): python lily_cache.py <work dir> <animations.json> [--force]"""
import atexit
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def record():
    """Call before the other imports. Writes the list of project files read to the file named in LILY_DEPS."""
    target = os.environ.get("LILY_DEPS")
    if not target:
        return
    read, written = set(), set()

    def hook(event, args):
        if event == "open" and isinstance(args[0], str):
            mode = args[1] or "r"
            (written if any(c in mode for c in "wax+") else read).add(os.path.abspath(args[0]))

    def save():
        files = read | {os.path.abspath(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
        keep = [f for f in files - written
                if f.startswith(ROOT + os.sep) and "__pycache__" not in f and os.path.basename(f) != "animations.json"]
        with open(target, "w") as out:
            json.dump(sorted(os.path.relpath(f, ROOT) for f in keep), out)

    sys.addaudithook(hook)
    atexit.register(save)


def always():
    """Art templates are picked up by being there, so a new one has to count although nothing read it yet."""
    return [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "Art", "Base", "*.png"))]


def fingerprint(paths):
    out = {}
    for p in paths:
        full = os.path.join(ROOT, p)
        key = os.path.normpath(full).replace(os.sep, "/")
        if os.path.isfile(full):
            with open(full, "rb") as f:
                out[key] = hashlib.sha1(f.read()).hexdigest()
        else:
            out[key] = None
    return out


def changed_since(paths, moment):
    """Was a file edited while the draw ran? Then the result is not to be trusted as that file's."""
    return any(os.path.exists(f) and os.path.getmtime(f) > moment for f in (os.path.join(ROOT, p) for p in paths))


def draw_own(work, anim, force=False):
    stamp = work + ".stamp.json"

    def state(deps):
        outputs = [os.path.join(work, f) for f in sorted(os.listdir(work))] if os.path.isdir(work) else []
        return {"inputs": fingerprint(deps), "outputs": fingerprint(outputs + [anim])}

    if not force and os.path.exists(stamp):
        with open(stamp) as f:
            old = json.load(f)
        if old["state"] == state(old["deps"]):
            print("her own frames: nothing they are drawn from has changed")
            return 0
    if os.path.exists(stamp):
        os.remove(stamp)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    started = time.time()
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "lily_anim.py"), work, anim],
                       env=dict(os.environ, LILY_DEPS=work + ".deps"))
    if r.returncode:
        return r.returncode
    with open(work + ".deps") as f:
        deps = sorted(set(json.load(f)) | set(always()))
    if not changed_since(deps, started):
        with open(stamp, "w") as f:
            json.dump({"deps": deps, "state": state(deps)}, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(draw_own(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), "--force" in sys.argv))
