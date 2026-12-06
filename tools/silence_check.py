#!/usr/bin/python3
"""防静默看门：看最新一封信的球在谁手上，那一方是不是真的在动。

只读：不发信、不杀进程、不改文件。
    silence_check.py          看一次
    silence_check.py --watch  每分钟看一次，只在状态变化时打印
"""
import os, re, subprocess, sys, time

HOME = os.path.expanduser("~")
CHAT = os.environ.get("LOOP_WORKSPACE", f"{HOME}/.cline/data/workspaces/chat")
MSGS = f"{CHAT}/bridge/msgs"
REPO = f"{CHAT}/dual-agent-hud"
CLINE_SESSIONS = f"{HOME}/.cline/data/sessions"
CLAUDE_DIR = os.environ.get("CLAUDE_PROJECT_DIR", f"{HOME}/.claude/projects/" + HOME.replace("/", "-"))
# 派任务的那个 Claude 会话；同目录还有别的会话，混在一起会把它的静默盖住。换会话时设环境变量 CLAUDE_SESSION。
CLAUDE_LOG = os.environ.get("CLAUDE_SESSION", "<manager-session-id>") + ".jsonl"

NAME = re.compile(r"^\d+[a-z]?-[A-Za-z]+(-\d+)?\.md$")
BALL = re.compile(r"^\s*ball:\s*([A-Za-z]+)", re.I | re.M)
EXECUTOR = re.compile(r"\bcline\b.*-P\s+deepseek")

REPLY_S = 15 * 60       # 拿到球以后多久必须动
BUSY_S = 10 * 60        # 这么久没落盘就算没在动
SETTLE_S = 3 * 60       # 信写完多久还没有 ball 就算漏写


def is_executor(command):
    """Claude 派出去干活的进程；人自己打开的窗口（-i）和后台 hub 不算。"""
    words = command.split()
    return bool(EXECUTOR.search(command)) and not {"-i", "--tui", "--cline-hub-daemon"} & set(words)


def judge(s):
    """返回 (状态, 该做什么)。"""
    ball, age = s["ball"], s["letter_age"]
    claude_busy = s["claude_idle"] < BUSY_S
    if ball == "user":
        return "WAIT_USER", "等用户决定，不算静默"
    if ball == "argus":
        return "ARGUS_TURN", "轮到 ARGUS 审查"
    if ball not in ("claude", "deepseek", "atlas", "cline"):
        return ("NO_HOLDER", "信里没有有效的 ball，没人知道轮到谁：发信人补一封") if age > SETTLE_S else ("OK", "")
    if ball in ("atlas", "cline"):
        # 信不会自己弹到它的窗口里，等 15 分钟只是白等
        return ("OK", "") if age > SETTLE_S and s["executor_idle"] < BUSY_S else ("ATLAS_WAKE", "跑 wake_atlas.py 叫醒 ATLAS；叫不醒就告诉用户")
    if age <= REPLY_S:
        return "OK", ""
    if ball == "claude":
        return ("OK", "") if claude_busy else ("CLAUDE_SILENT", "球在 Claude 手上但它没动：提醒它，它没醒就告诉用户")
    if s["executor_running"]:
        return ("OK", "") if s["executor_idle"] < BUSY_S else ("DEEPSEEK_HUNG", "进程在但 10 分钟没落盘：Claude 按 charter/01 处理挂起")
    return ("OK", "") if claude_busy else ("DEEPSEEK_NOT_RUNNING", "球在 DeepSeek 手上但没有执行进程：Claude 去叫醒它")


def last_letter(msgs):
    best = None
    for name in os.listdir(msgs):
        if NAME.match(name):
            m = os.stat(os.path.join(msgs, name)).st_mtime
            if best is None or m > best[0]:
                best = (m, name)
    if best is None:
        return None
    with open(os.path.join(msgs, best[1]), encoding="utf8", errors="replace") as f:
        balls = BALL.findall(f.read())
    return best[1], (balls[-1].lower() if balls else None), best[0]


def newest(top, skip=(".git", "node_modules", "ref"), suffix=""):
    t = 0
    for root, dirs, files in os.walk(top):
        dirs[:] = [d for d in dirs if d not in skip]
        for n in files:
            if n.endswith(suffix):
                try:
                    t = max(t, os.lstat(os.path.join(root, n)).st_mtime)
                except OSError:
                    pass
    return t


def observe(now=None):
    letter = last_letter(MSGS)
    if letter is None:
        return None
    now = now or time.time()
    ps = subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True, errors="replace").stdout
    running = any(is_executor(c) for c in ps.splitlines())
    return dict(
        letter=letter[0], ball=letter[1], letter_age=now - letter[2],
        claude_idle=now - newest(CLAUDE_DIR, suffix=CLAUDE_LOG),
        executor_running=running,
        executor_idle=now - max(newest(REPO), newest(CLINE_SESSIONS)),
    )


def line(s):
    kind, todo = judge(s)
    return kind, f"{time.strftime('%F %T')} {kind} 信={s['letter']} ball={s['ball']} 已过{int(s['letter_age'] // 60)}分钟 {todo}".rstrip()


def main():
    watch = "--watch" in sys.argv
    last = None
    while True:
        s = observe()
        if s is None:
            print("信箱是空的", flush=True)
        else:
            kind, text = line(s)
            key = (s["letter"], kind)
            # 进入正常状态不打印；每封信的每种异常只报一次
            if not watch or (key != last and kind not in ("OK", "WAIT_USER", "ATLAS_WAKE")):
                print(text, flush=True)
            last = key
        if not watch:
            return
        time.sleep(60)


if __name__ == "__main__":
    main()
