#!/usr/bin/python3
"""重启后先跑这个：十几行说清现在到哪了（只读，不用模型）。"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import silence_check as s

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = sorted((n for n in os.listdir(s.MSGS) if s.NAME.match(n)), key=lambda n: os.stat(os.path.join(s.MSGS, n)).st_mtime)
print("最近的信：")
for n in names[-5:]:
    p = os.path.join(s.MSGS, n)
    text = open(p, encoding="utf8", errors="replace").read()
    ball = s.BALL.findall(text)
    print(" ", time.strftime("%m-%d %H:%M", time.localtime(os.stat(p).st_mtime)), n, "球=" + (ball[-1] if ball else "—"), text.split("\n", 1)[0][:70])
print("最近的提交：")
print(subprocess.run(["git", "-C", s.REPO, "log", "--format=  %h %an %ad %s", "--date=format:%m-%d %H:%M", "-4"], capture_output=True, text=True).stdout.rstrip())
dirty = subprocess.run(["git", "--no-optional-locks", "-C", s.REPO, "status", "--short"], capture_output=True, text=True).stdout.split("\n")
print("未提交文件：", len([x for x in dirty if x]))
p = os.path.join(ROOT, "进度.md")
print(open(p, encoding="utf8").read().rstrip() if os.path.exists(p) else "没有 进度.md")
o = s.observe()
if o:
    print(s.line(o)[1])
