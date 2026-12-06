#!/usr/bin/python3
"""叫醒 ATLAS（VS Code 里 Cline 窗口的 DeepSeek）。

走 Cline 扩展自带的链接入口 vscode://saoudrizwan.claude-dev/task?prompt=…，它会在
Cline 窗口里新开一个任务并发送；原来的对话在历史里。VS Code 第一次会问是否允许，
要用户点一下。

    wake_atlas.py          球在 ATLAS 手上就叫醒它，等它真的开始动
    wake_atlas.py --dry    只看会不会叫
    wake_atlas.py --watch  一直看着，球一到就叫
"""
import glob, json, os, re, subprocess, sys, time
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from silence_check import MSGS, last_letter

LOG = os.path.join(HERE, "wake_atlas.log")
SESSIONS = os.path.expanduser("~/.cline/data/sessions")
NAME = re.compile(r"\d+[a-z]?-[A-Za-z]+(-\d+)?\.md")
BUSY_S = 5 * 60         # 叫醒会顶掉正在跑的任务，所以刚动过就不叫
HUNG_S = 45 * 60        # 会话自称在跑，但这么久没写一个字，才当它死了
MAX_PER_HOUR = 6
CONFIRM_S = 90


def decide(letter, ball, now, log, atlas_idle, vscode, running=False):
    """log = [(信, 时间)]。返回 (动作, 说明)。"""
    if ball not in ("atlas", "cline"):
        return "NOT_ITS_TURN", f"球在 {ball} 手上"
    if any(name == letter for name, _ in log):
        return "ALREADY_WOKEN", "这封信已经叫过一次；它没动就请用户看一眼窗口"
    if sum(1 for _, t in log if now - t < 3600) >= MAX_PER_HOUR:
        return "TOO_MANY", f"一小时内已叫 {MAX_PER_HOUR} 次，停下来等用户"
    if not vscode:
        return "NO_VSCODE", "VS Code 没开，请用户打开"
    if atlas_idle < (HUNG_S if running else BUSY_S):
        return "BUSY", "ATLAS 还在做，等它做完"
    return "WAKE", "叫醒"


def prompt_for(letter):
    if not NAME.fullmatch(letter):
        raise ValueError(letter)
    return (
        "你是 ATLAS。信箱来信，轮到你了。"
        f"先读规则 learning-loop 里要求的三份文件，再读 bridge/msgs/{letter} 全文，只做那封信要你做的事，"
        "做完按信箱协议在 bridge/msgs 写一封回信（发件名 atlas，末尾写 ball）。"
        "回完信先不要结束，在这个对话里等下一封："
        f"反复运行 /usr/bin/python3 -I {HERE}/wait_letter.py atlas --after 你刚处理的那封信的文件名。"
        "打印 NEW 就读那封信接着做；连续 15 次打印 NONE 就结束。"
    )


def uri_for(prompt):
    return "vscode://saoudrizwan.claude-dev/task?prompt=" + quote(prompt, safe="")


def read_log():
    out = []
    try:
        with open(LOG) as f:
            for line in f:
                d = json.loads(line)
                out.append((d["letter"], d["at"]))
    except FileNotFoundError:
        pass
    return out


def vscode_sessions():
    """[(会话 id, 最后写入时间, 是否自称在跑)]，只要 VS Code 来源的。"""
    out = []
    for meta in glob.glob(f"{SESSIONS}/*/*.json"):
        sid = os.path.basename(os.path.dirname(meta))
        if os.path.basename(meta) != f"{sid}.json":
            continue
        try:
            with open(meta) as f:
                d = json.load(f)
            if d.get("source") != "vscode":
                continue
            files = [p for p in (meta, meta[:-5] + ".messages.json") if os.path.exists(p)]
            out.append((sid, max(os.stat(p).st_mtime for p in files), d.get("status") == "running"))
        except (OSError, ValueError):
            continue
    return out


def new_session(before, after):
    """叫醒会顺手收掉旧任务，旧会话也会被写一下；只有新会话才算它真的动了。"""
    known = {s[0] for s in before}
    return next((s[0] for s in after if s[0] not in known), None)


def vscode_running():
    ps = subprocess.run(["ps", "-axo", "command="], capture_output=True, text=True, errors="replace").stdout
    return "Visual Studio Code.app/Contents/MacOS/" in ps


def step(dry=False):
    found = last_letter(MSGS)
    if not found:
        return "NOT_ITS_TURN", "信箱是空的"
    letter, ball, _ = found
    now = time.time()
    before = vscode_sessions()
    newest = max(before, key=lambda s: s[1], default=("", 0, False))
    idle = now - newest[1]
    act, why = decide(letter, ball, now, read_log(), idle, vscode_running(), newest[2])
    if act != "WAKE" or dry:
        return act, why
    with open(LOG, "a") as f:
        f.write(json.dumps({"letter": letter, "at": now}) + "\n")
    subprocess.run(["open", uri_for(prompt_for(letter))], check=True)
    while time.time() - now < CONFIRM_S:
        time.sleep(3)
        sid = new_session(before, vscode_sessions())
        if sid:
            return "AWAKE", f"ATLAS 动了，会话 {sid}，信 {letter}"
    return "NO_ANSWER", f"{CONFIRM_S} 秒内没动：VS Code 可能在等用户点“允许打开”，或 Cline 窗口没显示"


def main():
    last = None
    while True:
        act, why = step(dry="--dry" in sys.argv)
        text = f"{time.strftime('%F %T')} {act} {why}"
        quiet = act in ("NOT_ITS_TURN", "BUSY", "ALREADY_WOKEN", "AWAKE")
        if "--watch" not in sys.argv:
            print(text, flush=True)
            return
        if (act, why) != last and not quiet:
            print(text, flush=True)
        last = (act, why)
        time.sleep(30)


if __name__ == "__main__":
    main()
