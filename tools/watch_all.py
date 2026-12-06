#!/usr/bin/python3
"""本地看门，不用模型：叫醒 ATLAS；要人处理时弹 macOS 通知。"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import silence_check as s, wake_atlas as w

TELL = {"CLAUDE_SILENT", "DEEPSEEK_HUNG", "DEEPSEEK_NOT_RUNNING", "NO_HOLDER", "ARGUS_TURN", "NO_ANSWER", "TOO_MANY", "NO_VSCODE"}
told = set()


def tell(kind, text, letter):
    print(time.strftime("%F %T"), kind, letter, text, flush=True)
    if kind in TELL and (kind, letter) not in told:
        told.add((kind, letter))
        subprocess.run(["osascript", "-e", "on run a", "-e", 'display notification (item 1 of a) with title "四方循环"', "-e", "end run", f"{kind}：{text}"[:180]])


print("看门已开，Ctrl-C 停", flush=True)
last = None
while True:
    try:
        act, why = w.step()
        if act not in ("NOT_ITS_TURN", "BUSY", "ALREADY_WOKEN"):
            tell(act, why, w.last_letter(s.MSGS)[0])
        o = s.observe()
        kind, todo = s.judge(o) if o else ("OK", "")
        if kind not in ("OK", "ATLAS_WAKE") and (kind, o["letter"]) != last:
            tell(kind, todo, o["letter"])
        last = (kind, o["letter"]) if o else None
    except Exception as e:
        print(time.strftime("%F %T"), "ERROR", repr(e), flush=True)
    time.sleep(30)
