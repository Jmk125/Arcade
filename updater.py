"""Game updates for the arcade, straight from the private GitHub repo (its "release" branch).

Used by the launcher's SYSTEM > UPDATE GAMES screen. No pygame in here, so it can be tested on its own.

Safety rules:
  * It only runs on a machine that has an ".arcade-device" marker file (setup.sh creates it on the Pi).
    Your development PC never has one, so an update can never overwrite your work there.
  * Saves, scores, settings and logs are git-ignored, so an update never touches them.
  * The version you were on is remembered, so the last update can be undone.
"""
import os
import subprocess
from pathlib import Path

BRANCH = "release"
MARKER = ".arcade-device"
PREV = ".update_prev"
RESTART_FILES = ("launcher.py", "updater.py")


def enabled(root):
    root = Path(root)
    if not (root / MARKER).exists():
        return False, "UPDATES ARE ONLY FOR THE ARCADE MACHINE"
    if not (root / ".git").exists():
        return False, "UPDATES ARE NOT SET UP YET - RUN setup.sh"
    return True, ""


def git(root, *args, timeout=60):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C", GIT_ASKPASS="echo")
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, (p.stdout + p.stderr).strip()
    except FileNotFoundError:
        return 127, "git is not installed"
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except OSError as ex:
        return 1, str(ex)


def short(msg):
    lines = [l.strip() for l in (msg or "").splitlines() if l.strip()]
    return (lines[-1] if lines else "unknown error")[:90]


def version(root):
    rc, out = git(root, "log", "-1", "--pretty=%h  %cs", timeout=10)
    return out if rc == 0 else "unknown"


def can_undo(root):
    return (Path(root) / PREV).exists()


def check(root):
    """Ask GitHub what is new. Returns a dict with a 'state' of: disabled, offline, error, current or available."""
    ok, why = enabled(root)
    if not ok:
        return dict(state="disabled", msg=why)
    rc, out = git(root, "fetch", "--quiet", "origin", "+%s:refs/remotes/origin/%s" % (BRANCH, BRANCH), timeout=45)
    if rc != 0:
        low = out.lower()
        if any(s in low for s in ("could not resolve", "unable to access", "timed out", "network", "connection")) or rc == 124:
            return dict(state="offline", msg="CAN'T REACH GITHUB - CHECK THE INTERNET")
        if any(x in low for x in ("permission denied", "repository not found", "could not read from remote",
                                  "correct access rights", "authentication failed", "publickey")):
            return dict(state="error", msg="GITHUB REFUSED ACCESS - DEPLOY KEY PROBLEM")
        return dict(state="error", msg=short(out))
    rc, n = git(root, "rev-list", "--count", "HEAD..origin/" + BRANCH, timeout=15)
    if rc != 0 or not n.strip().isdigit():
        return dict(state="error", msg=short(n))
    behind = int(n)
    if behind == 0:
        return dict(state="current", behind=0, log=[])
    rc, log = git(root, "log", "--pretty=%s", "--max-count=8", "HEAD..origin/" + BRANCH, timeout=15)
    return dict(state="available", behind=behind, log=[l.strip() for l in log.splitlines() if l.strip()])


def post_update(root):
    """Run the repo's post_update.sh (installs any new Python packages, hides retired games...)."""
    script = Path(root) / "post_update.sh"
    if not script.exists():
        return 0, ""
    try:
        p = subprocess.run(["bash", str(script)], cwd=str(root), capture_output=True, text=True, timeout=600)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as ex:
        return 1, str(ex)


def apply(root):
    """Switch to the newest release. Returns state 'done' (with .restart and .changed) or 'error'."""
    root = Path(root)
    ok, why = enabled(root)
    if not ok:
        return dict(state="disabled", msg=why)
    # Ask GitHub again first: the last check can be hours old, and newer releases may be out since.
    latest = check(root)
    if latest["state"] not in ("current", "available"):
        return latest
    rc, head = git(root, "rev-parse", "HEAD", timeout=10)
    if rc != 0:
        return dict(state="error", msg=short(head))
    rc, files = git(root, "diff", "--name-only", "HEAD", "origin/" + BRANCH, timeout=20)
    changed = [f for f in files.splitlines() if f.strip()] if rc == 0 else []
    if latest["state"] == "current":
        return latest                      # nothing to do, and keep the undo point we already have
    rc, out = git(root, "reset", "--hard", "origin/" + BRANCH, timeout=120)
    if rc != 0:
        return dict(state="error", msg=short(out))
    try:
        (root / PREV).write_text(head.strip(), encoding="utf-8")
    except OSError:
        pass
    prc, pout = post_update(root)
    return dict(state="done", changed=len(changed), restart=any(f in RESTART_FILES for f in changed),
                post_ok=prc == 0, post=short(pout) if prc else "")


def undo(root):
    """Go back to the version we were on before the last update."""
    root = Path(root)
    ok, why = enabled(root)
    if not ok:
        return dict(state="disabled", msg=why)
    try:
        prev = (root / PREV).read_text(encoding="utf-8").strip()
    except OSError:
        return dict(state="error", msg="NOTHING TO UNDO")
    rc, files = git(root, "diff", "--name-only", "HEAD", prev, timeout=20)
    changed = [f for f in files.splitlines() if f.strip()] if rc == 0 else []
    rc, out = git(root, "reset", "--hard", prev, timeout=120)
    if rc != 0:
        return dict(state="error", msg=short(out))
    try:
        (root / PREV).unlink()
    except OSError:
        pass
    prc, pout = post_update(root)
    return dict(state="undone", changed=len(changed), restart=any(f in RESTART_FILES for f in changed))
