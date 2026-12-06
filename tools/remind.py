#!/usr/bin/python3
"""ATLAS 回信后提醒 Claude 和 ARGUS，不用模型。

    remind.py send 0146-atlas-1.md   ATLAS 写完信后跑：记一行，弹一条通知
    remind.py wait                   Claude 放后台：ATLAS 有新信就打印文件名并结束
    remind.py wait argus             ARGUS 放后台：三方的信都汇总；ATLAS 来信、球到 argus、或循环里没人在动，就打印并结束
"""
import os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from silence_check import MSGS, REPLY_S, judge, observe

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "remind.log")
STEP_S = 10


def atlas_letters(msgs):
    return {n for n in os.listdir(msgs) if "-atlas-" in n and n.endswith(".md")}


def wait(msgs, sleep=time.sleep):
    seen = atlas_letters(msgs)
    while True:
        sleep(STEP_S)
        new = sorted(atlas_letters(msgs) - seen)
        if new:
            return new


SEEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "argus.seen")
OTHERS = re.compile(r"^\d+-(claude|atlas|deepseek)-\d+\.md$")


def brief(msgs, name):
    """(标题, 球)；信还没写完（没有 EOF 行）返回 None。"""
    with open(os.path.join(msgs, name), encoding="utf-8", errors="replace") as f:
        text = f.read()
    if not re.search(r"^EOF msg", text, re.M):
        return None
    balls = re.findall(r"^ball:\s*(\w+)", text, re.M)
    return text.split("\n", 1)[0].lstrip("# "), balls[-1] if balls else "-"


def collect(msgs, seen_file):
    """上次之后三方的新信（按编号），不含 ARGUS 自己的。"""
    seen = set()
    if os.path.exists(seen_file):
        with open(seen_file, encoding="utf-8") as f:
            seen = set(f.read().split())
    out = []
    for n in sorted(os.listdir(msgs)):
        if OTHERS.match(n) and n not in seen:
            b = brief(msgs, n)
            if b:
                out.append((n,) + b)
    return out


def mark(names, seen_file):
    with open(seen_file, "a", encoding="utf-8") as f:
        f.writelines(n + "\n" for n in names)


SILENT = {"CLAUDE_SILENT", "DEEPSEEK_HUNG", "DEEPSEEK_NOT_RUNNING", "NO_HOLDER"}


def silence(o):
    """同时沉默：返回 (状态, 该做什么)，没有就 None。等用户不算。"""
    if not o:
        return None
    kind, todo = judge(o)
    if kind in SILENT or (kind == "ATLAS_WAKE" and o["letter_age"] > REPLY_S):
        return kind, todo
    return None


def wait_argus(msgs, seen_file, sleep=time.sleep, look=lambda: None):
    while True:
        o = look()
        bad = silence(o)
        if bad:
            key = f"{bad[0]}:{o['letter']}"
            told = open(seen_file, encoding="utf-8").read().split() if os.path.exists(seen_file) else []
            if key not in told:
                mark([key], seen_file)
                return [(o["letter"], f"同时沉默 {bad[0]}：{bad[1]}", o["ball"])]
        got = collect(msgs, seen_file)
        if any("-atlas-" in n or ball == "argus" for n, _, ball in got):
            mark([g[0] for g in got], seen_file)
            return got
        sleep(STEP_S)


def send(name, msgs, log, notify):
    if name not in atlas_letters(msgs):
        return False
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%F %T')} {name} 提醒=claude,argus\n")
    notify(f"ATLAS 来信 {name}，提醒 Claude、ARGUS")
    return True


def mac(text):
    subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "四方循环"', "-e", "end run", text], check=True)


def main():
    a = sys.argv[1:]
    if a == ["wait"]:
        print("ATLAS 新信 " + " ".join(wait(MSGS)), flush=True)
    elif a == ["wait", "argus"]:
        for n, title, ball in wait_argus(MSGS, SEEN, look=observe):
            print(f"{n} 球={ball} {title}", flush=True)
    elif len(a) == 2 and a[0] == "send":
        ok = send(os.path.basename(a[1]), MSGS, LOG, mac)
        print("已提醒 claude、argus" if ok else "没提醒：信箱里没有这封 ATLAS 的信")
        sys.exit(0 if ok else 1)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
