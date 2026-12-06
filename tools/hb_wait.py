#!/usr/bin/python3
"""hb_wait -- Gary 用的阻塞等心跳（一条命令等完，不轮询发命令，E046）。

    hb_wait.py --role Logos --done 'S2-12 (完成|阻塞)' [--pid 1234] [--stale 900] [--hb 路径]
    hb_wait.py --role Atlas --done '^S2-29 (完成|阻塞)' --check   # 只看，不等

只认角色位置：行必须是 `[时间][<role>][在做][状态]` 开头，角色写在第二个方括号里才算；
别的角色在正文里提到 "Logos" 不算（Gary 的行常写 "等 Logos…"）。
--done 的正则只对「在做」栏匹配：在做 = `[<role>][` 之后、行尾 `][状态]` 之前的文本
（状态 ∈ 开始/进行/完成/阻塞）。所以 `^` 锚在「在做」栏开头，不是整行开头；
pattern 以 `^` 开头时，启动会往 stderr 打一行 `hb_wait: 注意 ^ 锚在「在做」栏开头，不是整行开头`。
（S2-31：旧版对整行搜，行首是 `[2026-…`，`--done '^S2-29 …'` 永不命中。）

--check 不等待：拿 --done 试心跳文件最后 200 行里该角色的行，逐行打印命中行和条数后退出，
起等待器前先验 pattern。--hb 指定心跳文件（默认 00-状态/心跳.md），测试用临时文件。
只看启动之后新追加的行。

退出码：0 看到完成/阻塞行；2 角色超过 --stale 秒没写新行（默认 15 分钟，
基础要求第九节 + 用户 11-29「执行方 ≤15 分钟写一行心跳」）；3 --pid 进程已退出
且没有完成行；4 总时限 --max 到了。--check：0 有命中 / 1 无命中。
"""
import argparse
import os
import re
import sys
import time

HB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "00-状态", "心跳.md")
STATUS = r"(开始|进行|完成|阻塞)"


def doing_field(raw, role):
    """`[时间][<role>][在做][状态]` → 在做 栏；不是该角色的行或格式不合 → None。"""
    m = re.match(r"^\[[^\]]*\]\[%s\]\[(.*)\]\[%s\]$" % (re.escape(role), STATUS), raw)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True)
    ap.add_argument("--done", required=True,
                    help="regex on the 在做 field（^ 锚在「在做」栏开头，不是整行开头）")
    ap.add_argument("--pid", type=int, default=0)
    ap.add_argument("--stale", type=int, default=900)
    ap.add_argument("--max", type=int, default=6 * 3600)
    ap.add_argument("--poll", type=int, default=20)
    ap.add_argument("--check", action="store_true",
                    help="不等待：只试 pattern，打印最后 200 行里的命中行与条数后退出（0 有 / 1 无）")
    ap.add_argument("--hb", default=HB, help="心跳文件（默认 00-状态/心跳.md）")
    a = ap.parse_args()

    if a.done.startswith("^"):
        print("hb_wait: 注意 ^ 锚在「在做」栏开头，不是整行开头", file=sys.stderr, flush=True)
    role_line = re.compile(r"^\[[^\]]+\]\[%s\]\[" % re.escape(a.role))
    done = re.compile(a.done)
    hb = os.path.abspath(a.hb)

    if a.check:
        with open(hb, "rb") as f:
            lines = f.read().decode("utf-8", "replace").splitlines()[-200:]
        hits = 0
        for raw in lines:
            if not role_line.match(raw):
                continue
            field = doing_field(raw, a.role)
            if field is not None and done.search(field):
                hits += 1
                print(raw, flush=True)
        print("CHECK: 命中 %d 条" % hits, flush=True)
        return 0 if hits else 1

    with open(hb, "rb") as f:
        f.seek(0, 2)
        pos = f.tell()
    start = last = time.time()
    print("hb_wait: role=%s done=/%s/ pid=%s stale=%ss" % (a.role, a.done, a.pid or "-", a.stale), flush=True)
    while True:
        alive = True
        if a.pid:
            try:
                os.kill(a.pid, 0)
            except OSError:
                alive = False          # 先查进程再读文件：退出前写的最后一行不会漏
        with open(hb, "rb") as f:
            f.seek(pos)
            chunk = f.read()
            pos = f.tell()
        for raw in chunk.decode("utf-8", "replace").splitlines():
            if not role_line.match(raw):
                continue
            last = time.time()
            print("SEEN " + raw, flush=True)
            field = doing_field(raw, a.role)
            if field is not None and done.search(field):
                print("DONE", flush=True)
                return 0
        now = time.time()
        if now - last > a.stale:
            print("STALE: %s 已 %d 秒没写心跳" % (a.role, now - last), flush=True)
            return 2
        if not alive:
            print("DIED: pid %d 已退出，没有完成/阻塞行" % a.pid, flush=True)
            return 3
        if now - start > a.max:
            print("MAX: 总时限到", flush=True)
            return 4
        time.sleep(a.poll)


if __name__ == "__main__":
    sys.exit(main())
