"""Test and screenshot session: a server and an off-screen, muted game client with the built mod, driven step by step.

    python tools/shots/session.py [--seed 20261216] [--playstyle creativebuilding] [--zip bin/Release/outdoorpower_<version>.zip] [--vd 192]

Uses the VS Backrooms client rig (..\\VS Backrooms\\tools\\clientrig\\rig.py) with this repo's ShotBot (tools/shots/shotbot, from
VS Cycle's). Once the client is in the world, append steps to <root>/in.txt, one per line:
    bot: <shotbot line>      e.g. bot: tp 100 120 -40   bot: attack 3000   bot: shot name
    cmd: <chat line>         a command from the player, waiting for its reply (staging: /shot ..., see ShotBotServer.cs)
    server: <console line>   a server console command
    sleep: <ms>
    quit                     close the client and the server
Results go to <root>/out.txt; shots are <root>/run/bot/<name>.png. <root> is %LOCALAPPDATA%\\vsope-shots.
Takes the machine's client locks (lane 1, vs-client, ma-autoshot, in that order). A focus guard hands the focus back whenever the
client takes it. The copied clientsettings.json (it holds the login session) is deleted when the session ends.
"""
import argparse
import ctypes
import glob
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
os.environ.setdefault("VINTAGE_STORY", r"G:\Games\Vintagestory")
ROOT = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "vsope-shots")
os.environ["BACKROOMS_RIG_ROOT"] = ROOT
RIG = os.path.abspath(os.path.join(REPO, "..", "VS Backrooms", "tools", "clientrig"))
sys.path.insert(0, RIG)
import rig  # noqa: E402

SHOTBOT_OUT = os.path.join(HERE, "shotbot", "out", "Mods", "shotbot")
VD = 192
ZIP = None
EXTRA = []


sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # block info of other mods holds characters the console lacks


def prepare_mods(mods, root):
    """Client and server mods: the mod zip and the ShotBot fork (its server half adds the /shot staging commands)."""
    os.makedirs(mods, exist_ok=True)
    for old in glob.glob(os.path.join(mods, "*.zip")):
        os.remove(old)
    shutil.copy(ZIP, mods)
    for z in EXTRA:
        shutil.copy(z, mods)
    shutil.rmtree(os.path.join(mods, "shotbot"), ignore_errors=True)
    shutil.copytree(SHOTBOT_OUT, os.path.join(mods, "shotbot"))
    smods = os.path.join(root, "servermods")
    shutil.rmtree(smods, ignore_errors=True)
    os.makedirs(smods)
    shutil.copy(ZIP, smods)
    for z in EXTRA:
        shutil.copy(z, smods)
    shutil.copytree(SHOTBOT_OUT, os.path.join(smods, "shotbot"))
    return smods


_prepare_client_data = rig.prepare_client_data


def prepare_client_data(data):
    _prepare_client_data(data)
    p = os.path.join(data, "clientsettings.json")
    with open(p, encoding="utf-8") as f:
        s = json.load(f)
    s["intSettings"]["viewDistance"] = VD
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)


def running_clients():
    """Clients of this game install only. The client is single-instance per install: other sessions' rigs run clients
    from their own copies of the game (e.g. G:\\Games\\realworld-vs-lane2) and do not take ours over, nor we theirs."""
    import subprocess
    exe = os.path.normcase(os.path.abspath(rig.CLIENT))
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='Vintagestory.exe'\" | "
          "ForEach-Object { \"$($_.ProcessId)|$($_.ExecutablePath)\" }")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return rig.running_clients_all()
    pids = []
    for line in out.splitlines():
        pid, _, path = line.strip().partition("|")
        if path and os.path.normcase(os.path.abspath(path)) == exe:
            pids.append(pid)
    return pids


rig.running_clients_all = rig.running_clients
rig.running_clients = running_clients
rig.prepare_mods = prepare_mods
rig.prepare_client_data = prepare_client_data


LOCKS = [os.path.join(os.environ["LOCALAPPDATA"], "realworld-rig-lane1.lock"), os.path.join(os.environ["LOCALAPPDATA"], "vs-client.lock"),
         os.path.join(os.environ["TEMP"], "ma-autoshot.lock")]


def alive(pid):
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
    k.CloseHandle(ctypes.c_void_p(h))
    return code.value == 259


def take_locks(maxwait=3600):
    """Every lock in the shared order; only a lock whose owner process is gone is cleared."""
    taken, end = [], time.time() + maxwait
    try:
        for path in LOCKS:
            told = False
            while True:
                try:
                    os.mkdir(path)
                    with open(os.path.join(path, "owner"), "w") as f:
                        f.write(f"{os.getpid()} vsope-session")
                    taken.append(path)
                    break
                except FileExistsError:
                    try:
                        owner = open(os.path.join(path, "owner")).read().strip()
                    except OSError:
                        owner = ""
                    first = owner.split(" ")[0]
                    if first.isdigit() and not alive(int(first)):
                        tomb = path + f".stale-{os.getpid()}"
                        try:
                            os.rename(path, tomb)
                            shutil.rmtree(tomb, ignore_errors=True)
                            rig.log(f"cleared the stale {path} ({owner})")
                        except OSError:
                            pass
                        continue
                    if not told:
                        rig.log(f"waiting for {path}, held by '{owner}'")
                        told = True
                    if time.time() > end:
                        raise RuntimeError(f"{path} is still held by '{owner}'")
                    time.sleep(3)
    except BaseException:
        release_locks(taken)
        raise
    return taken


def release_locks(taken):
    for path in reversed(taken):
        try:
            if open(os.path.join(path, "owner")).read().startswith(f"{os.getpid()} "):
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass


HANDBACK = ("import ctypes,sys;u=ctypes.windll.user32;h=int(sys.argv[1]);"
            "u.SetForegroundWindow(ctypes.c_void_p(h)) or u.SetForegroundWindow(ctypes.c_void_p(u.GetShellWindow()))")


def focus_guard(run, stop):
    """Whenever the client is the foreground window the focus goes back to the window the user was in. A process may set the
    foreground only while it is young, so a refused hand-back is done by a fresh one."""
    u, user, n = rig.user32, None, 0
    while not stop.is_set():
        fg = u.GetForegroundWindow()
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        if run.client is None or pid.value != run.client.pid:
            user = fg or user
        else:
            t0 = time.time()
            u.SetForegroundWindow(user or u.GetShellWindow())
            if u.GetForegroundWindow() == fg:
                subprocess.run([sys.executable, "-I", "-c", HANDBACK, str(user or 0)], creationflags=0x08000000, timeout=10)
            n += 1
            rig.log(f"focus handed back #{n} after {int((time.time() - t0) * 1000)} ms, ok {u.GetForegroundWindow() != fg}")
        stop.wait(0.1)


def main():
    global VD, ZIP
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", default="20261216")
    ap.add_argument("--port", type=int, default=42991)
    ap.add_argument("--vd", type=int, default=VD)
    ap.add_argument("--zip", default=None)
    ap.add_argument("--with", dest="extra", nargs="*", default=[], help="zips of other mods to load too (their own rules apply: only for testing)")
    ap.add_argument("--playstyle", default="creativebuilding", help="e.g. surviveandbuild (then /gamemode creative)")
    a = ap.parse_args()
    VD = a.vd
    EXTRA[:] = [os.path.abspath(z) for z in a.extra]
    ZIP = os.path.abspath(a.zip) if a.zip else sorted(glob.glob(os.path.join(REPO, "bin", "Release", "outdoorpower_*.zip")), key=os.path.getmtime)[-1]
    a.mods = os.path.join(ROOT, "clientmods")
    a.world = {"worldType": "standard", "playStyle": a.playstyle}
    inp, outp = os.path.join(ROOT, "in.txt"), os.path.join(ROOT, "out.txt")
    os.makedirs(ROOT, exist_ok=True)
    for f in (inp, outp):
        open(f, "w").close()
    rig.log("mod zip " + ZIP)
    run = rig.Run(a)

    def out(line):
        with open(outp, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    locks = take_locks()
    os.environ["VS_CLIENT_LOCK_HELD"] = "1"
    stop = threading.Event()
    threading.Thread(target=focus_guard, args=(run, stop), daemon=True).start()
    try:
        run.start()
        out("READY player " + str(run.player))
        pos, n = 0, 0
        while True:
            with open(inp, encoding="utf-8") as f:
                f.seek(pos)
                chunk = f.read()
            lines = chunk.split("\n")
            if not chunk.endswith("\n"):
                lines, rest = lines[:-1], lines[-1]
            else:
                rest = ""
            pos += len(chunk.encode("utf-8")) - len(rest.encode("utf-8"))
            quit_ = False
            for line in lines:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line == "quit":
                    quit_ = True
                    break
                n += 1
                kind, _, text = line.partition(":")
                run.run_step(n, {kind.strip(): text.strip()})
                st = run.steps[-1]
                out(f"{n} {'ok' if st['ok'] else 'FAIL'} {kind.strip()}: {text.strip()} | {st['detail']}")
            if quit_ or (run.client and run.client.poll() is not None):
                out("QUIT" if quit_ else "CLIENT EXITED " + str(run.crash))
                break
            time.sleep(0.3)
    except Exception as e:  # noqa: BLE001
        out("FAILED " + repr(e))
        rig.log("FAILED " + repr(e))
    finally:
        run.finish(False)
        stop.set()
        release_locks(locks)
        # The game keeps a .bkp of its settings beside them: the login is in both.
        for path in glob.glob(os.path.join(glob.escape(run.cdata), "clientsettings*")):
            try:
                os.remove(path)
            except OSError as e:
                out("LOGIN COPY LEFT BEHIND " + path + " " + repr(e))
        out("DONE")


if __name__ == "__main__":
    main()
