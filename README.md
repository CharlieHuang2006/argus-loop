# ARGUS Loop — a multi-agent learning loop

A file-based protocol for running several AI coding agents as one team: a **coordinator**
that talks to the human and reviews, a **manager** that splits work into tickets, and
**executors** that write the code. Errors found in review go into a ledger, lessons go into
a shared file that every agent reads before its next task — so the team gets better from
round to round instead of repeating itself.

It has run real hardware/software projects since November 2026 (a radiation-mapping robot,
an ESP32 board cluster, an Orange Pi edge-AI stack). Everything here is plain Markdown plus
a few stdlib Python watchdogs; no framework, no server.

## Origin

The loop's concept, roles and rules were designed by **Charlie Huang (黄振豪)**,
independently. The protocol text was written down by the agents from his spoken
instructions, which are quoted verbatim in the documents (marked 用户原话 / 原文照录).

Dated record (from the working files; this repository itself was published on 2026-12-07):

| Date | What | Where it shows |
|---|---|---|
| 2026-11-21 | File mailbox between Claude and DeepSeek; Claude reviews, DeepSeek does the bulk work | `charter/CHANGELOG.md` |
| 2026-11-22 | Big loop / small loop workflow (3 small loops by default) | `charter/CHANGELOG.md` |
| 2026-11-23 | Four agents + the human; ARGUS as reviewer and anti-silence watchdog; error ledger and lessons | `protocol/基础要求.md` §1–6, `protocol/矩阵.md` |
| 2026-11-27 | Three-tier role protocol: ARGUS (top coordinator) → Gary (manager) → Atlas / Logos (executors), heartbeat file, tickets, single delivery gate | `protocol/基础要求.md` §9 |
| 2026-12-01 | 10-minute coordinator patrol; lessons synced every round | `protocol/基础要求.md` §9.v, §9.w |

At GTC Washington, D.C. (keynote 2026-12-01), NVIDIA and Anthropic showed a similar
arrangement — a Claude coordinator, a second-level Claude agent and worker agents below it.
The design here was arrived at separately; the dates above are the record.

## Roles

| Code name | What it is | Job |
|---|---|---|
| **User** | the human | ideas, decisions, starts each big loop; talks only to ARGUS |
| **ARGUS** | Claude (desktop app) | top coordinator: writes the round's intent from the user's words, opens the other sessions, patrols every 10 min, reviews the delivery. Never writes features |
| **Gary** | Claude Code (VS Code) | manager: splits intent into one-thing-per-ticket work orders, rules on conflicts, pre-reviews and writes `DONE` |
| **Atlas** | DeepSeek in the VS Code Cline panel | executor, tier 1 |
| **Logos** | DeepSeek via the `cline` CLI, started by Gary | executor, tier 2; may hand edge tasks to an ESP32 "mini team" |

```
 User ──► ARGUS ──意图.md──► Gary ──03-工单/──► Atlas / Logos
            ▲                  │                     │
            └──── review ◄── 02-交付/<loop>.md ◄─────┘   (DONE + list)
                     │
          04 错误账本 / 05 教训  ◄── read by everyone before the next task
```

All coordination goes through files: `00-状态/心跳.md` (append-only heartbeat:
`[time][role][doing][start|progress|done|blocked]`), `00-状态/状态.md` (who holds the ball),
tickets, one delivery file per loop. No agent talks to another directly or edits another's
files. Ten minutes without a heartbeat from the agent you are waiting on = it is hung.

## What is in this repository

| Path | Contents |
|---|---|
| `protocol/基础要求.md` | the full protocol (Chinese). §9 is the current role protocol and overrides §1–8 |
| `protocol/矩阵.md` | who does / advises / reviews / decides each thing, and how information flows |
| `charter/` | the earlier mailbox charter: workflow, roles and cost, mailbox format, safety and approvals |
| `agents/cline-global-rule.md` | the global rule the DeepSeek agents load to learn who they are |
| `learning/错误账本.md` | the error ledger (E###): every mistake review found, with a reproduction and its status |
| `learning/教训.md` | lessons (L##) distilled from the ledger, each with a "done when" standard |
| `data/run-record.md` | real-use record: 1139 heartbeat lines, 126 tickets, 53 errors, 15 lessons over 2026-11-27 – 12-08, with verbatim sample lines |
| `templates/00-状态/` | empty heartbeat / status / intent files to start a loop |
| `tools/` | stdlib Python: `where.py` (where are we after a restart), `silence_check.py` (who holds the ball, are they moving), `wake_atlas.py`, `wait_letter.py`, `remind.py`, `hb_wait.py`, `watch_all.py`, with tests |

Paths inside the documents are written as `<LOOP_ROOT>`, `<WORKSPACE>`, `<MINI_TEAM_ROOT>`,
`<SD_CARD>`; set them to your own layout. `silence_check.py` reads `LOOP_WORKSPACE`,
`CLAUDE_PROJECT_DIR` and `CLAUDE_SESSION` from the environment.

```bash
cd tools && python3 -m unittest discover -p 'test_*.py'   # 41 tests
```

## What is not here

Full run logs, tickets, mailbox letters, the user's verbatim requirement files and the project
code the loop produced are kept private. The ledger and lessons mention those projects by
round number (T, S2, M1, OP1, OP2) so the reasoning stays readable. Totals and sample lines from the run are in
[`data/run-record.md`](data/run-record.md).

## How this was built

The concept and rules are the human author's. The documents and tools were written by the
AI agents described above (Claude by Anthropic, DeepSeek), under his direction and review.

## Licence

- `tools/` — MIT (`LICENSE-MIT`)
- everything else — CC BY 4.0 (`LICENSE-CC-BY`)

Machine-readable per-file licensing is in `REUSE.toml`.

### Attribution (required)

Both licences require credit. If you use, copy, adapt or build on this loop, its protocol or
its tools, credit the author like this:

> ARGUS Loop by Charlie Huang (黄振豪) — https://github.com/CharlieHuang2006/argus-loop — CC BY 4.0 / MIT

- Documents (CC BY 4.0): give that credit, link the licence, and say if you changed anything.
- Tools (MIT): keep the copyright line and licence text in every copy or substantial portion.

See also `NOTICE`.

署名要求：使用、复制、修改或基于本项目再开发，都必须按上面的格式署名作者 Charlie Huang（黄振豪）并附链接；
修改过的文档要注明改了什么。

---

# 中文简介

用户（黄振豪）独立构思的多智能体学习循环：ARGUS 协调和审查，Gary 拆工单，Atlas / Logos
执行；所有沟通走文件，心跳防静默，错误进账本、教训每轮同步，下次开工先读。协议全文见
`protocol/基础要求.md`，第九节为准。时间线见上方 Origin 一节。
真实运行统计（2026-11-27 至 12-08：心跳 1139 行、工单 126 张、错误 53 条、教训 15 条）见
`data/run-record.md`。
