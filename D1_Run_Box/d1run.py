#!/usr/bin/env python3
"""D1 第 6 天绕箱子的实验 P61 到 P66：在 operator 的 Mac 上跑，狗上用的是现成的 ~/d1_walk/d1_walk.py（不改它）。

  python3 d1run.py            跑排期里的下一趟（会先检查，要在键盘上输入「走」才动）
  python3 d1run.py P62        指定跑哪一趟
  python3 d1run.py stop       叫停：松杆、蹲下、趴平（另开一个窗口用；跑的窗口里按回车也一样）
  python3 d1run.py check      只检查狗，不动
  python3 d1run.py list       看排期和每趟的结果
  python3 d1run.py show P61   只看这一趟的动作，不连狗

前方防撞是关的（--no-eye），狗看见箱子、人和别的东西都不会停，只会照着路线走。狗身上没有急停按钮，断网时叫停发不出去。
"""
import csv, fcntl, json, os, queue, re, select, shlex, signal, subprocess, sys, termios, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = Path(os.environ.get("D1RUN_OUT", str(HERE / "runs")))
HOST = os.environ.get("D1_HOST", "d1.invalid")
SOCK = Path.home() / ".adp_d1_ssh" / ("robot-user-%s-22" % HOST)
SSH = [os.environ.get("D1RUN_SSH", "ssh"), "-S", str(SOCK)]
USER = "robot-user@" + HOST
SHA = "e5cd45b7a4783673883b3c386d5971ab816c0eb5eba11f1a279cc0ec9091680e"   # 狗上 d1_walk.py，和 12-22 走通 P46 的是同一份

# One（P61、P63、P65）：一个箱子，从左边绕过去，就是计划里的 113.14 / 120 / 56.57 厘米。
# Two（P62、P64、P66）：两个箱子。计划里原来那条会碰箱子，这条是 12-22 重新设计的，从两个箱子的左边整个绕过去，不从中间穿。
# 都没有按实测步长改过，和第 5 天的做法一样。起点：趴着时鼻尖对准 E 的下沿、头朝 H（第 5 天也是这样摆的）。
ROUTES = {"One": "left=45 pause=3 walk=1.1314 pause=3 right=45 pause=3 walk=1.2 pause=3 right=45 pause=3 walk=0.5657 pause=30",
          "Two": "left=75 pause=3 walk=1.2423 pause=3 right=75 pause=3 walk=1.2785 pause=3 right=45 pause=3 walk=1.1314 pause=30"}
PLAN = {"P61": "One", "P63": "One", "P65": "One", "P62": "Two","P64": "Two", "P66": "Two"}
DONE_BEFORE = {}
NAME = {"One": "一个箱子", "Two": "两个箱子"}
BOX = {"One": "box1 center 120,20; 35 long x 23 wide x 12.5 high", "Two": "box1 center 80,60; 35 x 23 x 12.5 high; box2 center 160,-20; 29.5 x 22 x 11.2 high"}
START = "prone, nose at lower edge of E, facing H"
# 离狗近的那条边，正中间在哪。长边都顺着前方
SETUP = {"One": ["只放大箱子（35×23）：近边正中在 E 往前 102.5、往左 20 厘米。小箱子拿走"],
         "Two": ["大箱子（35×23）：近边正中在 E 往前 62.5、往左 60 厘米", "小箱子（29.5×22）：近边正中在 E 往前 145.25、往右 20 厘米"]}
CLEAR = {"One": "1.7", "Two": "2.4"}

MOVING = r"^[^ ]*[Pp]ython[^ ]* .*d1_walk[.]py (run|route|stand)"
# 先杀走路程序再松杆趴下；趴完再查一遍，万一叫停时程序正好刚启动、漏掉了，就再来一次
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
    except OSError: pass    # 窗口被关掉时也要把叫停发完


def big(*lines):
    say("\a\n" + "=" * 56)
    for l in lines: say("  " + l)
    say("=" * 56 + "\n")


def dog(cmd, timeout=20, raw=False):
    """在狗上跑一条命令，返回 (退出码, 输出)。只用已经登录好的连接。放在单独的会话里，按 Ctrl-C 不会打断它"""
    try:
        p = subprocess.run(SSH + ["-o", "BatchMode=yes", "-o", "ConnectTimeout=5", USER, cmd], stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL if raw else subprocess.STDOUT, timeout=timeout, start_new_session=True)
        return p.returncode, p.stdout if raw else p.stdout.decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        return 255, b"" if raw else "狗 %d 秒没有回应" % timeout


def connect():
    SOCK.parent.mkdir(mode=0o700, exist_ok=True)
    if dog("true", 8)[0] == 0: return
    say("\n还没登录狗。下面请输入狗的登录密码（直接输给 ssh，本程序看不到也不保存）。")
    # 存活检测放宽到 60 秒：网络抖一下时连接还在，叫停还能发出去
    subprocess.call(SSH + ["-o", "ControlMaster=auto", "-o", "ControlPersist=2h", "-o", "ConnectTimeout=8",
                           "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=12", USER, "true"])
    code, out = dog("true", 8)
    if code: sys.exit("没连上狗（%s）。看看狗开机了没有、和这台 Mac 是不是同一个 WiFi。%s" % (HOST, out[-200:]))


def stop():
    say(">>> 正在叫停 ...")
    code, out = dog(STOP, 30)
    say(out)
    if code: big("叫停没有确认成功！人离开狗的前方。", "跑的窗口会一直重发；另开窗口叫停的，再双击一次 stop.command")
    elif "趴平了" in out: say(">>> 已叫停，狗趴平了。")
    else: say(">>> 叫停已发出，但没看到趴平的确认。请现场看一眼，没趴平就再运行一次 stop。")
    return code


def load():
    out = []
    for p in sorted(RUNS.glob("*/run.json")):
        try: out.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError: say("读不了", p)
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
    """已经动过狗的编号。没动起来的不占编号；中止的占，不能用补跑顶替"""
    return {r["trial"] for r in rs if r["status"] != "NOT_STARTED"} | set(DONE_BEFORE)


def ask(text): return input(text).strip()


def ask_number(text, lo, hi):
    while True:
        s = ask(text).replace("－", "-").replace("。", ".")
        if not s: return ""
        try: v = float(s)
        except ValueError: say("  请只输数字，不知道就直接回车"); continue
        if lo <= v <= hi: return v
        say("  这个数不像厘米数（应在 %g 到 %g），再看一眼" % (lo, hi))


def key_pressed():
    """按了回车没有。窗口被关掉时算按了一次，之后不再读键盘"""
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
    """一边显示狗的输出一边等回车叫停。返回 (退出码或 None, 输出, 有没有叫停)"""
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
        if want_stop:              # 断网时发不出去就一直重发，直到成功
            want_stop = stop() != 0
            if want_stop: time.sleep(1)
        while code is None:
            try: raw = q.get_nowait()
            except queue.Empty: break
            if raw is None: p.wait(); p = None; time.sleep(.5); break
            last = time.time()
            if raw == b"\x01\n": continue
            if not raw.endswith(b"\n"): continue    # 断在半行，重连后从这一行头上再读
            sent += len(raw); line = raw.decode("utf-8", "replace").rstrip()
            if line.startswith("exit="): code = int(line[5:]); break
            got.append(line); say("  " + line)
            if line.endswith("停 30 秒"):
                big("狗到终点了，站 30 秒。现在就在地上贴一个标记：机身正中间的正下方。", "趴下时身子会挪，趴下以后再量就不准了。")
        if code is None and time.time() - last > 3 and time.time() - warn > 5:
            warn = time.time()
            big("和狗的连接断了 %d 秒，现在叫停可能发不出去！" % (warn - last), "人离开狗的前方。狗会自己走完这一趟再趴下。")
    if p: p.kill()
    return code, got, stopped


def run(trial):
    route, rs = PLAN[trial], load(); steps = ROUTES[route]; taken = used(rs)
    todo = [t for t in PLAN if t not in taken]
    say("\n%s  %s，从左边绕过去  目标：前 240 厘米，左 40 厘米" % (trial, NAME[route])); say("动作：站起 -> " + " -> ".join(steps.split()) + " -> 趴平")
    if trial in taken:
        say("\n注意：%s 已经跑过了%s。再跑只能记成补充数据，不能顶替原来那趟。" % (trial, "（%s）" % DONE_BEFORE[trial] if trial in DONE_BEFORE else ""))
        if ask("确定要再跑一次，输入 重跑 并回车；不跑直接回车：") != "重跑": return 1
    elif todo and trial != todo[0]:
        say("\n注意：下一趟该是 %s，不是 %s。" % (todo[0], trial))
        if ask("确定要跳着跑，输入 跳过 并回车；不跑直接回车：") != "跳过": return 1

    connect(); say("\n正在检查狗 ...")
    code, out = dog("python3 -I -c \"import hashlib,os;print(hashlib.sha256(open(os.path.expanduser('~/d1_walk/d1_walk.py'),'rb').read()).hexdigest())\"")
    if code or out != SHA: say("狗上的 d1_walk.py 和第 5 天用的那份不一样，不跑。先问一下是谁改的。\n" + out[-200:]); return 1
    code, out = dog("cd ~/d1_walk && python3 -I d1_walk.py check", 25); say(out)
    if code: say("检查没过，不跑。"); return 1
    b = time.time(); code, _ = dog("true", 5); b = time.time() - b
    if code or b > 1.5: say("和狗的网络太慢（%.1f 秒），叫停会来不及，先不跑。" % b); return 1

    big("前方防撞是关的，狗看见箱子和人都不会停。开始前看一遍：", "1. 狗趴着，鼻尖对准 E 的下沿，头正对 H。头千万别偏右，偏右就会靠近箱子",
        "2. 这一趟是【%s】。箱子重新量过，长边顺着前方：" % NAME[route], *("   " + l for l in SETUP[route]),
        "3. E 往左 %s 米、往前 3 米以内，除了箱子没有人、没有东西；人站在右边，离 E 到 H 这条线 1 米以上" % CLEAR[route],
        "4. 录像已经开了，能拍到起点、箱子和终点", "", "跑的时候按【回车】就是叫停，大约 8 秒趴平。看着要碰箱子就按。")
    flush_keys()
    if ask("都好了，输入 走 并回车；不跑直接回车：") != "走": say("没有动狗。"); return 1

    n = 1 + sum(r["trial"] == trial for r in rs); tag = "%s_a%d" % (trial, n); stamp = time.strftime("%Y%m%d_%H%M%S"); log = "run_%s_%s.log" % (tag, stamp[9:])
    r = dict(trial=trial, attempt=n, route=route, steps=steps, start=time.strftime("%Y-%m-%d %H:%M:%S"), status="UNKNOWN", exit_code="",
             front_avoidance="off", box_cm=BOX[route], start_pose=START, controller_sha256=SHA, folder="%s_%s" % (tag, stamp), dog_log=log)
    save(r)
    stopper = threading.Event()
    for g in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(g, lambda *_: stopper.set())   # Ctrl-C、关窗口也算叫停
    inner = "python3 -I d1_walk.py run --live --no-eye %s >> \"$0\" 2>&1; echo \"exit=$?\" >> \"$0\"" % steps
    code, out = dog("cd ~/d1_walk || exit 9; pgrep -f %s > /dev/null && { echo 狗上已经有别的动作程序在跑; exit 8; }; "
                    "set -C; : > %s || exit 7; set +C; nohup sh -c %s %s > /dev/null 2>&1 < /dev/null & echo started"
                    % (shlex.quote(MOVING.replace("stand)", "stand|lie|stop)")), log, shlex.quote(inner), log), 10)
    began = code == 0 and out.endswith("started")
    if code in (7, 8, 9):      # 狗明确说了没启动
        say("没有启动：", out); r.update(status="NOT_STARTED", dog_log="", notes=out[-200:]); save(r); return 1
    if not began:
        say("启动这一步没有收到确认：", out); say("为了保险，发一次叫停。"); stop()
        c, _ = dog("test -s ~/d1_walk/" + log, 8)
        if c == 1:
            say("狗上没有这一趟的日志，没有动起来。"); r.update(status="NOT_STARTED", dog_log="", notes="启动没有确认"); save(r); return 1
        r["notes"] = "启动没有收到确认，已叫停"
    else: say("\n已经开始。按回车 = 叫停。\n")
    code, got, stopped = follow(log, stopper, not began)
    signal.signal(signal.SIGINT, signal.default_int_handler)
    for g in (signal.SIGTERM, signal.SIGHUP): signal.signal(g, signal.SIG_DFL)

    text = "\n".join(got); stood = re.search(r"^ *[\d.]+ 站起$", text, re.M) and "还是没站起来" not in text
    r["exit_code"] = "" if code is None else code
    r["status"] = "UNKNOWN" if code is None else "COMPLETED" if code == 0 else "NOT_STARTED" if not stood else "STOPPED" if stopped or code == 137 else "ABORTED"
    m = re.search(r"狗自己估的终点：前 (-?\d+) 厘米，左 (-?\d+) 厘米", text)
    if m: r["robot_est_x_cm"], r["robot_est_y_cm"] = int(m[1]), int(m[2])
    m = re.search(r"记录： *\S*?(rec_\w+\.csv)", text)
    if m: r["dog_rec"] = m[1]
    save(r)
    for name in filter(None, (log, r.get("dog_rec"))):
        c, body = dog("cat ~/d1_walk/" + name, 30, raw=True)
        if c == 0: (RUNS / r["folder"] / name).write_bytes(body)
        else: say("没拷回来：%s（还在狗上 ~/d1_walk/）" % name)
    say("\n结果：" + {"COMPLETED": "走完了", "STOPPED": "被叫停", "ABORTED": "中途自己停了，原因见上面「中止」那一行", "NOT_STARTED": "没有动起来，编号不占用，可以再跑",
                    "UNKNOWN": "没收到狗的结束消息，请现场看一眼狗，再运行 python3 d1run.py check"}[r["status"]])
    if r["status"] == "NOT_STARTED": return 1

    flush_keys()    # 叫停时多按的回车不要当成答案
    say("\n下面填记录。碰没碰箱子一定要填，别的不知道就直接回车。")
    try:
        while r.get("contact") not in (0, 1): r["contact"] = {"有": 1, "碰了": 1, "1": 1, "没有": 0, "没": 0, "0": 0}.get(ask("碰到箱子或别的东西没有（有 / 没有）："))
        save(r)
        if r["status"] == "COMPLETED":
            r["x_forward_cm"] = ask_number("终点标记离 E 往前多少厘米：", -50, 450); save(r)
            r["y_left_cm"] = ask_number("往左多少厘米（往右填负数）：", -200, 200); save(r)
        r["notes"] = ask("录像文件名、备注："); save(r)
    except (EOFError, KeyboardInterrupt, OSError): save(r); say()
    left = [t for t in PLAN if t not in used(load())]
    say("\n已存到 %s" % (RUNS / r["folder"])); say("下一趟：%s，%s，箱子要重新摆、重新量。先把狗搬回 E 点，鼻尖对 E 的下沿，头正对 H。" % (left[0], NAME[PLAN[left[0]]]) if left else "\nP61 到 P66 都跑过了。")
    return 0 if r["status"] == "COMPLETED" else 3


def listing():
    rs = load()
    for t, route in PLAN.items():
        mine = [r for r in rs if r["trial"] == t]
        say(t, route.ljust(7), "; ".join("第%d次 %s %s 前%s 左%s" % (r["attempt"], r["start"][5:16], r["status"], r.get("x_forward_cm", ""), r.get("y_left_cm", ""))
                                          for r in mine) or DONE_BEFORE.get(t, "还没跑"))


def main(a):
    what = a[0] if a else ""
    if what in ("-h", "--help", "help"): say(__doc__); return 0
    if what == "list" and len(a) == 1: listing(); return 0
    if what == "show" and len(a) == 2 and a[1].upper() in PLAN:
        t = a[1].upper(); say(t, PLAN[t], "站起 -> " + " -> ".join(ROUTES[PLAN[t]].split()) + " -> 趴平"); return 0
    if what == "stop" and len(a) == 1:
        code = stop()
        if code == 255 and sys.stdin.isatty(): connect(); code = stop()   # 共用连接没了，重新登录再叫停
        return code
    if what == "check" and len(a) == 1:
        connect(); code, out = dog("cd ~/d1_walk && python3 -I d1_walk.py check", 25); say(out); return code
    if len(a) > 1 or (what and what.upper() not in PLAN): say("不认识：", " ".join(a), "\n"); say(__doc__); return 2
    if not sys.stdin.isatty(): say("要由现场的人在终端里运行，不能放在后台或由别的程序代跑。"); return 2
    RUNS.mkdir(parents=True, exist_ok=True); lock = open(RUNS / ".lock", "w")
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: say("另一个窗口正在跑，先等它结束。"); return 2
    left = [t for t in PLAN if t not in used(load())]
    if not what and not left: say("P61 到 P66 都跑过了。"); return 0
    return run(what.upper() or left[0])


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError): say("\n已退出，没有动狗。"); sys.exit(130)
