#!/usr/bin/python3
"""在同一个对话里等下一封信（只读）。

    wait_letter.py atlas --after 0140-claude-1.md [--secs 100]

球到你手上就打印那封信的文件名（NEW …）；时间到了打印 NONE。
"""
import os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from silence_check import MSGS, last_letter

ALIAS = {"cline": "atlas"}
STEP_S = 5


def check(msgs, who, after):
    found = last_letter(msgs)
    if not found:
        return None
    name, ball, _ = found
    return name if ALIAS.get(ball, ball) == who and name != after else None


def wait(msgs, who, after, secs, sleep=time.sleep):
    spent = 0
    while True:
        name = check(msgs, who, after)
        if name or spent >= secs:
            return name
        sleep(STEP_S)
        spent += STEP_S


def main():
    a = sys.argv[1:]
    who = a[0]
    after = a[a.index("--after") + 1] if "--after" in a else ""
    secs = int(a[a.index("--secs") + 1]) if "--secs" in a else 100
    name = wait(MSGS, who, after, secs)
    print(f"NEW {name}" if name else "NONE", flush=True)


if __name__ == "__main__":
    main()
