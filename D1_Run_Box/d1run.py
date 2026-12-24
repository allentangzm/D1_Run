#!/usr/bin/env python3
"""D1 Day 6 box trials P61–P66. The Mac used the existing ~/d1_walk/d1_walk.py on the robot without modifying it.

  python3 d1run.py            Select the next scheduled trial. Checks and explicit GO confirmation are required.
  python3 d1run.py P62        Select a specific trial
  python3 d1run.py stop       Request a stop, release control and return to prone. Enter in the active terminal also requests a stop.
  python3 d1run.py check      Check status without motion
  python3 d1run.py list       List the schedule and results
  python3 d1run.py show P61   Preview the actions offline

Historical archive only. Front obstacle protection was disabled (--no-eye). The robot followed a fixed route without stopping for boxes, people or other objects. This program assumed no onboard emergency stop. Network loss prevents remote stopping.
"""
import csv, fcntl, json, os, queue, re, select, shlex, signal, subprocess, sys, termios, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Match the English event labels in this offline archive.
LOG_LABELS = json.loads((HERE / "../controller_labels.json").read_text(encoding="utf-8"))
RUNS = Path(os.environ.get("D1RUN_OUT", str(HERE / "runs")))
HOST = os.environ.get("D1_HOST", "d1.invalid")
SOCK = Path.home() / ".adp_d1_ssh" / ("robot-user-%s-22" % HOST)
SSH = [os.environ.get("D1RUN_SSH", "ssh"), "-S", str(SOCK)]
USER = "robot-user@" + HOST
SHA = "e5cd45b7a4783673883b3c386d5971ab816c0eb5eba11f1a279cc0ec9091680e"   # Onboard d1_walk.py used for P46 on December 22

# One (P61, P63, P65) passes left of a single box. Planned legs measured 113.14, 120 and 56.57 cm.
# Two-box trials (P62, P64, P66) offered the on-site operator two routes with the same box placement.
#   TwoMiddle passes between the boxes. The planned start risked contact with the larger box. On December 23 measured errors informed revised turns and distances.
#   TwoLeft passes left of both boxes. Designed on December 22.
# As on Day 5, One and TwoLeft omit measured stride corrections. The prone start placed the nose at the lower edge of E facing H.
ROUTES = {"One": "left=45 pause=3 walk=1.1314 pause=3 right=45 pause=3 walk=1.2 pause=3 right=45 pause=3 walk=0.5657 pause=30",
          "TwoMiddle": "walk=1.12 pause=3 left=35 pause=3 walk=0.7 pause=3 right=40 pause=3 walk=0.65 pause=30",
          "TwoLeft": "left=75 pause=3 walk=1.2423 pause=3 right=75 pause=3 walk=1.2785 pause=3 right=45 pause=3 walk=1.1314 pause=30"}
WAY = {"One": "left detour", "TwoMiddle": "between the boxes", "TwoLeft": "left of both boxes"}
CHOICE = {"1": "TwoMiddle", "2": "TwoLeft"}
PLAN = {"P61": "One", "P63": "One", "P65": "One", "P62": "Two", "P64": "Two", "P66": "Two"}
DONE_BEFORE = {}
NAME = {"One": "One box", "Two": "Two boxes"}
BOX = {"One": "box1 center 120,20; 35 long x 23 wide x 12.5 high", "Two": "box1 center 80,60; 35 x 23 x 12.5 high; box2 center 160,-20; 29.5 x 22 x 11.2 high"}
START = "prone, nose at lower edge of E, facing H"
# Near-edge midpoints relative to E. Long edges face forward.
SETUP = {"One": ["Large box only (35 × 23 cm). Near-edge midpoint 102.5 cm forward and 20 cm left of E. Small box removed."],
         "Two": ["Large box (35 × 23 cm). Near-edge midpoint 62.5 cm forward and 60 cm left of E.", "Small box (29.5 × 22 cm). Near-edge midpoint 145.25 cm forward and 20 cm right of E."]}
CLEAR = {"One": "1.7", "TwoMiddle": "1.7", "TwoLeft": "2.4"}
AIM = {"One": "A rightward heading error brings the robot closer to the box.",
       "TwoMiddle": "The middle route allows about 10 cm per side. The original head-to-tail offset tolerance relative to E–H was 3 cm. Either heading error risks contact, especially to the right.",
       "TwoLeft": "A rightward heading error brings the robot closer to the box."}

MOVING = r"^[^ ]*[Pp]ython[^ ]* .*d1_walk[.]py (run|route|stand)"
# Stop the walking process, release control and return to prone. Recheck for a process that started during the stop request.
STOP = ("cd ~/d1_walk || exit 9; for i in 1 2 3; do pkill -KILL -f {0}; python3 -I d1_walk.py stop; r=$?; "
        "pgrep -f {0} > /dev/null || break; r=8; done; rm -f \"${{D1_PIDF:-/tmp/d1_walk.pid}}\"; exit $r").format(shlex.quote(MOVING))
FOLLOW = """
import sys, time
f = open(sys.argv[1], 'rb'); f.seek(int(sys.argv[2])); end = time.time() + 240; beat = 0; w = sys.stdout.buffer; b = b''
while time.time() < end:
    b += f.readline()
    if b.endswith(b'\\n'):
        w.write(b); w.flush()
        if b.startswith(b'exit='): break
        b = b''; continue
    if time.time() - beat > .5: w.write(b'\\x01\\n'); w.flush(); beat = time.time()
    time.sleep(.05)
"""


def say(*a):
    try: print(*a, flush=True)
    except OSError: pass    # Finish sending the stop request even if the window closes.


def big(*lines):
    say("\a\n" + "=" * 56)
    for l in lines: say("  " + l)
    say("=" * 56 + "\n")


def dog(cmd, timeout=20, raw=False):
    """Return (exit code, output) for one remote command on the existing connection. A separate session isolates it from Ctrl-C."""
    try:
        p = subprocess.run(SSH + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5", USER, cmd], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL if raw else subprocess.STDOUT, timeout=timeout, start_new_session=True)
        return p.returncode, p.stdout if raw else p.stdout.decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        return 255, b"" if raw else "No response from the robot for %d seconds" % timeout


def connect():
    SOCK.parent.mkdir(mode=0o700, exist_ok=True)
    if dog("true", 8)[0] == 0: return
    say("\nNo active login. SSH handles authentication directly. This program cannot read or store the password.")
    # The 60-second keepalive allows a brief interruption before losing the stop channel.
    subprocess.call(SSH + ["-o", "ControlMaster=auto", "-o", "ControlPersist=2h", "-o", "ConnectTimeout=8",
                           "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=12", USER, "true"])
    code, out = dog("true", 8)
    if code: sys.exit("Cannot reach the robot (%s). Check its power and Wi-Fi connection to the Mac. %s" % (HOST, out[-200:]))


def stop():
    say(">>> Requesting stop ...")
    code, out = dog(STOP, 30)
    say(out)
    if code: big("Stop unconfirmed! Keep clear of the front of the robot.", "The active terminal will retry. A separate stop window requires another stop request.")
    elif LOG_LABELS["prone"] in out: say(">>> Stop confirmed. The robot reported a prone posture.")
    else: say(">>> Stop sent. Prone posture unconfirmed. Verify in person and repeat the stop request if needed.")
    return code


def load():
    out = []
    for p in sorted(RUNS.glob("*/run.json")):
        try: out.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError: say("Cannot read", p)
    return sorted(out, key=lambda r: r["start"])


FIELDS = ["trial", "attempt", "route", "start", "status", "exit_code", "front_avoidance", "x_forward_cm", "y_left_cm",
          "contact", "notes", "box_cm", "start_pose", "robot_est_x_cm", "robot_est_y_cm", "steps", "controller_sha256", "dog_log", "dog_rec", "folder"]


def save(r):
    d = RUNS / r["folder"]; d.mkdir(parents=True, exist_ok=True)
    tmp = d / "run.json.tmp"; tmp.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8"); tmp.replace(d / "run.json")
    tmp = RUNS / "results.csv.tmp"
    with open(tmp, "w", newline="", encoding="utf-8-sig") as h:
        w = csv.DictWriter(h, FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(load())
    tmp.replace(RUNS / "results.csv")


def used(rs):
    """Return IDs with motion. Aborted runs retain their IDs. Retries cannot replace them. A failed start does not consume an ID."""
    return {r["trial"] for r in rs if r["status"] != "NOT_STARTED"} | set(DONE_BEFORE)


def ask(text): return input(text).strip()


def choose(rs):
    """Return the selected two-box route name, or None to cancel. Enter keeps a previous choice if available."""
    old = [r for r in rs if r["route"] in CHOICE.values() and r["status"] != "NOT_STARTED"]
    say("\nTwo routes share the same box positions.")
    say("  1  Middle route. About 10 cm per side. Historical model estimate of contact was 7% to 8% per trial. Alignment matters.")
    say("  2  Left detour. About 40 cm to the boxes. The historical model predicted no contact. This longer path required 2.4 m on the left.")
    if old: say("%s used %s. Pool the three trials only if all used the same route." % (old[-1]["trial"], WAY[old[-1]["route"]]))
    while True:
        s = ask("Select 1 or 2, then press Enter. Enter alone %s > " % ("keeps the previous route" if old else "cancels")).replace(chr(0xFF11), "1").replace(chr(0xFF12), "2")
        if not s: return old[-1]["route"] if old else None
        if s in CHOICE: break
        say("  Enter 1 or 2 only")
    if old and CHOICE[s] != old[-1]["route"]: say("  Route changed. Do not pool this trial with %s." % old[-1]["trial"])
    return CHOICE[s]


def ask_number(text, lo, hi):
    while True:
        s = ask(text).replace(chr(0xFF0D), "-").replace(chr(0x3002), ".")
        if not s: return ""
        try: v = float(s)
        except ValueError: say("  Enter a number or press Enter for unknown."); continue
        if lo <= v <= hi: return v
        say("  Check the distance in centimeters. Expected %g to %g." % (lo, hi))


def key_pressed():
    """Check for Enter. Treat a closed window as one press and stop reading input."""
    if key_pressed.gone: time.sleep(.1); return False
    try:
        if not select.select([sys.stdin], [], [], .1)[0]: return False
        key_pressed.gone = not sys.stdin.readline()
    except (OSError, ValueError): key_pressed.gone = True
    return True


key_pressed.gone = False


def flush_keys():
    try: termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except (termios.error, OSError, ValueError): pass


def follow(log, stopper, stopped=False):
    """Display controller output and watch for Enter. Return (exit code or None, output, stop requested)."""
    got, sent, code = [], 0, None
    begin = last = time.time(); warn = 0; p = None; q = queue.Queue(); want_stop = False

    def read(proc):
        for raw in proc.stdout: q.put(raw)
        q.put(None)

    while code is None and time.time() - begin < 260:
        if p is None:
            p = subprocess.Popen(SSH + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5", USER,
                                        "cd ~/d1_walk && python3 -I -u -c %s %s %d" % (shlex.quote(FOLLOW), log, sent)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
            threading.Thread(target=read, args=(p,), daemon=True).start()
        if key_pressed() or stopper.is_set():
            stopper.clear(); stopped = want_stop = True
        if want_stop:              # Retry an undelivered stop until it succeeds.
            want_stop = stop() != 0
            if want_stop: time.sleep(1)
        while code is None:
            try: raw = q.get_nowait()
            except queue.Empty: break
            if raw is None: p.wait(); p = None; time.sleep(.5); break
            last = time.time()
            if raw == b"\x01\n": continue
            if not raw.endswith(b"\n"): continue    # Read an incomplete line again after reconnection.
            sent += len(raw); line = raw.decode("utf-8", "replace").rstrip()
            if line.startswith("exit="): code = int(line[5:]); break
            got.append(line); say("  " + line)
            if line.endswith(LOG_LABELS["final_hold"]):
                big("Final 30-second hold. Mark the floor directly below the body center now.", "The body shifts when lying down. Measure while standing.")
        if code is None and time.time() - last > 3 and time.time() - warn > 5:
            warn = time.time()
            big("Disconnected for %d s. Stop requests may fail!" % (warn - last), "Keep clear of the front of the robot. The controller may finish the route before lying down.")
    if p: p.kill()
    return code, got, stopped


def run(trial):
    boxes, rs = PLAN[trial], load(); taken = used(rs)
    todo = [t for t in PLAN if t not in taken]
    say("\n%s  %s  Target 240 cm forward and 40 cm left" % (trial, NAME[boxes]))
    if trial in taken:
        say("\nWarning. Trial %s has already run%s. Keep a retry separate from the original result." % (trial, " (%s)" % DONE_BEFORE[trial] if trial in DONE_BEFORE else ""))
        if ask("Type REPEAT and press Enter to confirm a retry. Enter alone cancels > ") != "REPEAT": return 1
    elif todo and trial != todo[0]:
        say("\nThe schedule calls for %s before %s." % (todo[0], trial))
        if ask("Type SKIP and press Enter to confirm a change of order. Enter alone cancels > ") != "SKIP": return 1

    route = choose(rs) if boxes == "Two" else boxes
    if not route: say("No motion requested."); return 1
    steps = ROUTES[route]; say("\nRoute  %s\nActions  stand -> " % WAY[route] + " -> ".join(steps.split()) + " -> prone")

    connect(); say("\nChecking robot status ...")
    code, out = dog("python3 -I -c \"import hashlib,os;print(hashlib.sha256(open(os.path.expanduser('~/d1_walk/d1_walk.py'),'rb').read()).hexdigest())\"")
    if code or out != SHA: say("The onboard d1_walk.py differs from the Day 5 version. Start blocked. Investigate the change.\n" + out[-200:]); return 1
    code, out = dog("cd ~/d1_walk && python3 -I d1_walk.py check", 25); say(out)
    if code: say("Check failed. Start blocked."); return 1
    b = time.time(); code, _ = dog("true", 5); b = time.time() - b
    if code or b > 1.5: say("Connection delay (%.1f s) prevents timely stopping. Start blocked." % b); return 1

    big("Warning. Front protection is off. The robot will not stop for people or boxes. Preflight checklist", "1. Robot prone, nose at the lower edge of E, head facing H. " + AIM[route],
        "2. Trial (%s), %s. Box positions remeasured, long sides aligned forward." % (NAME[boxes], WAY[route]), *("   " + l for l in SETUP[boxes]),
        "3. Historical setup had only boxes within %s m left and 3 m ahead of E. Observers stood to the right, over 1 m from the E–H line." % CLEAR[route],
        "4. Camera recording the start, boxes and finish", "", "Enter requests a stop. The historical estimate was about 8 s to lie down. Request an immediate stop if contact seems imminent.")
    flush_keys()
    if ask("Only when ready, type GO and press Enter. Enter alone cancels > ") != "GO": say("No motion requested."); return 1

    n = 1 + sum(r["trial"] == trial for r in rs); tag = "%s_a%d" % (trial, n); stamp = time.strftime("%Y%m%d_%H%M%S"); log = "run_%s_%s.log" % (tag, stamp[9:])
    r = dict(trial=trial, attempt=n, route=route, steps=steps, start=time.strftime("%Y-%m-%d %H:%M:%S"), status="UNKNOWN", exit_code="",
             front_avoidance="off", box_cm=BOX[boxes], start_pose=START, controller_sha256=SHA, folder="%s_%s" % (tag, stamp), dog_log=log)
    save(r)
    stopper = threading.Event()
    for g in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(g, lambda *_: stopper.set())   # Ctrl-C and window closure also request a stop.
    inner = "python3 -I d1_walk.py run --live --no-eye %s >> \"$0\" 2>&1; echo \"exit=$?\" >> \"$0\"" % steps
    code, out = dog("cd ~/d1_walk || exit 9; pgrep -f %s > /dev/null && { echo Another motion process is running; exit 8; }; "
                    "set -C; : > %s || exit 7; set +C; nohup sh -c %s %s > /dev/null 2>&1 < /dev/null & echo started"
                    % (shlex.quote(MOVING.replace("stand)", "stand|lie|stop)")), log, shlex.quote(inner), log), 10)
    began = code == 0 and out.endswith("started")
    if code in (7, 8, 9):      # Controller explicitly reported that motion did not start.
        say("Did not start.", out); r.update(status="NOT_STARTED", dog_log="", notes=out[-200:]); save(r); return 1
    if not began:
        say("Start unconfirmed.", out); say("Sending a precautionary stop."); stop()
        c, _ = dog("test -s ~/d1_walk/" + log, 8)
        if c == 1:
            say("The robot has no log for this trial. Motion did not start."); r.update(status="NOT_STARTED", dog_log="", notes="Start unconfirmed"); save(r); return 1
        r["notes"] = "Start unconfirmed. Stop requested."
    else: say("\nStarted. Press Enter to request a stop.\n")
    code, got, stopped = follow(log, stopper, not began)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    for g in (signal.SIGTERM, signal.SIGHUP): signal.signal(g, signal.SIG_DFL)

    text = "\n".join(got); stood = re.search(r"^ *[\d.]+ " + re.escape(LOG_LABELS["stand"]) + r"$", text, re.M) and LOG_LABELS["stand_failed"] not in text
    r["exit_code"] = "" if code is None else code
    r["status"] = "UNKNOWN" if code is None else "COMPLETED" if code == 0 else "NOT_STARTED" if not stood else "STOPPED" if stopped or code == 137 else "ABORTED"
    m = re.search(re.escape(LOG_LABELS["endpoint"]) + r" (-?\d+) " + re.escape(LOG_LABELS["left"]) + r" (-?\d+) " + re.escape(LOG_LABELS["cm"]), text)
    if m: r["robot_est_x_cm"], r["robot_est_y_cm"] = int(m[1]), int(m[2])
    m = re.search(re.escape(LOG_LABELS["record"]) + r" *\S*?(rec_\w+\.csv)", text)
    if m: r["dog_rec"] = m[1]
    save(r)
    for name in filter(None, (log, r.get("dog_rec"))):
        c, body = dog("cat ~/d1_walk/" + name, 30, raw=True)
        if c == 0: (RUNS / r["folder"] / name).write_bytes(body)
        else: say("Could not retrieve %s. It remains in ~/d1_walk/ on the robot." % name)
    say("\nResult  " + {"COMPLETED": "Completed", "STOPPED": "Stopped by request", "ABORTED": "Controller aborted the trial. See the reason in the log above.", "NOT_STARTED": "No motion. The ID remains available for a retry.",
                    "UNKNOWN": "No completion message. Check the robot in person before a status check."}[r["status"]])
    if r["status"] == "NOT_STARTED": return 1

    flush_keys()    # Discard extra Enter presses from the stop request.
    say("\nRecord contact with the box. Press Enter for other unknowns.")
    try:
        while r.get("contact") not in (0, 1): r["contact"] = {"yes": 1, "y": 1, "1": 1, "no": 0, "n": 0, "0": 0}.get(ask("Contact with a box or other object (yes / no) > "))
        save(r)
        if r["status"] == "COMPLETED":
            r["x_forward_cm"] = ask_number("Forward distance from E to the endpoint mark (cm) > ", -50, 450); save(r)
            r["y_left_cm"] = ask_number("Left displacement (cm, negative for right) > ", -200, 200); save(r)
        r["notes"] = ask("Video filename and notes > "); save(r)
    except (EOFError, KeyboardInterrupt, OSError): save(r); say()
    left = [t for t in PLAN if t not in used(load())]
    say("\nSaved to %s" % (RUNS / r["folder"])); say("Next trial %s, %s. Reset and resurvey the boxes. Reset at E, nose above the lower edge and head facing H." % (left[0], NAME[PLAN[left[0]]]) if left else "\nP61–P66 have all been attempted.")
    return 0 if r["status"] == "COMPLETED" else 3


def listing():
    rs = load()
    for t, route in PLAN.items():
        mine = [r for r in rs if r["trial"] == t]
        say(t, route.ljust(7), "; ".join("Attempt %d %s %s %s forward %s left %s" % (r["attempt"], r["start"][5:16], WAY.get(r["route"], r["route"]), r["status"], r.get("x_forward_cm", ""), r.get("y_left_cm", ""))
                                          for r in mine) or DONE_BEFORE.get(t, "Pending"))


def main(a):
    what = a[0] if a else ""
    if what in ("-h", "--help", "help"): say(__doc__); return 0
    if what == "list" and len(a) == 1: listing(); return 0
    if what == "show" and len(a) == 2 and a[1].upper() in PLAN:
        t = a[1].upper()
        for k in (CHOICE.values() if PLAN[t] == "Two" else [PLAN[t]]): say(t, WAY[k] + "  stand -> " + " -> ".join(ROUTES[k].split()) + " -> prone")
        return 0
    if what == "stop" and len(a) == 1:
        code = stop()
        if code == 255 and sys.stdin.isatty(): connect(); code = stop()   # Reconnect if the shared connection has closed, then request another stop.
        return code
    if what == "check" and len(a) == 1:
        connect(); code, out = dog("cd ~/d1_walk && python3 -I d1_walk.py check", 25); say(out); return code
    if len(a) > 1 or (what and what.upper() not in PLAN): say("Unknown option", " ".join(a), "\n"); say(__doc__); return 2
    if not sys.stdin.isatty(): say("An on-site operator must use an interactive terminal. Background and automated starts are prohibited."); return 2
    RUNS.mkdir(parents=True, exist_ok=True); lock = open(RUNS / ".lock", "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: say("Another session is active. Wait for it to finish."); return 2
    left = [t for t in PLAN if t not in used(load())]
    if not what and not left: say("P61–P66 have all been attempted."); return 0
    return run(what.upper() or left[0])


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError): say("\nExited without requesting motion."); sys.exit(130)
