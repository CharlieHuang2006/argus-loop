import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "hb_wait.py")

# Gary 给的复现（S2-31）：行格式 `[时间][角色][在做][状态]`
S229_DONE = "[2026-11-30 14:16][Atlas][S2-29 完成：整卡 dump 已存][完成]"
GARY_LINE = "[2026-11-30 14:20][Gary][等 Atlas S2-29 完成][进行]"
S228_DONE = "[2026-11-30 14:20][Atlas][S2-28 补记][完成]"
# 完成字样只在状态栏、在做栏只顺带提 S2-29：旧代码对整行搜会误命中
S228_DONE_MENTION = "[2026-11-30 14:21][Atlas][S2-28 补记（S2-29 前置）][完成]"


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.hb = os.path.join(self.t.name, "心跳.md")
        with open(self.hb, "w", encoding="utf-8") as f:
            f.write("[2026-11-30 14:00][Atlas][S2-27 完成][完成]\n")

    def tearDown(self):
        self.t.cleanup()

    def run_wait(self, args, append=None, timeout=25):
        """起等待器，读到启动行（pos 已定）后追加 append，再多等 timeout 收尾。"""
        cmd = [sys.executable, SCRIPT, "--hb", self.hb, "--poll", "1",
               "--stale", "2", "--max", "20"] + list(args)
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8")
        try:
            head = p.stdout.readline()      # 启动行，说明 pos 已取
            if append is not None:
                with open(self.hb, "a", encoding="utf-8") as f:
                    f.write(append + "\n")
            out, err = p.communicate(timeout=timeout)
            return p.returncode, head + out, err
        finally:
            if p.poll() is None:
                p.kill()
                p.communicate()

    def run_check(self, args):
        cmd = [sys.executable, SCRIPT, "--hb", self.hb, "--check"] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


class DoneOnDoingField(Base):
    def test_1_caret_matches_doing_field_start(self):
        # 旧代码：^ 锚在整行开头（行首是 [2026-…）→ 永不命中 → stale 2
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "^S2-29 (完成|阻塞)"],
                                   S229_DONE)
        self.assertEqual(rc, 0, out)

    def test_2_unanchored_matches_doing_field(self):
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "S2-29 (完成|阻塞)"],
                                   S229_DONE)
        self.assertEqual(rc, 0, out)

    def test_3_another_roles_line_is_not_hit(self):
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "S2-29 (完成|阻塞)"],
                                   GARY_LINE)
        self.assertEqual(rc, 2, out)
        self.assertIn("STALE", out)   # 不是 argparse 之类别的 2

    def test_4_status_bar_word_does_not_count(self):
        # 在做栏是 S2-28，完成只在状态栏 → 不命中（旧代码整行搜：这里没有 S2-29，同样不命中）
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "S2-29.*完成"], S228_DONE)
        self.assertEqual(rc, 2, out)
        self.assertIn("STALE", out)

    def test_4b_doing_field_mention_plus_status_word_does_not_count(self):
        # 旧代码整行搜 S2-29.*完成 会越过在做栏边界命中状态栏的「完成」→ 误判 0
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "S2-29.*完成"],
                                   S228_DONE_MENTION)
        self.assertEqual(rc, 2, out)
        self.assertIn("STALE", out)

    def test_5_caret_warns_on_stderr(self):
        cmd = [sys.executable, SCRIPT, "--hb", self.hb, "--poll", "1",
               "--stale", "1000", "--max", "1", "--role", "Atlas", "--done", "^S2-29"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=25)
        self.assertIn("^ 锚在「在做」栏开头", r.stderr)

    def test_6_check_reports_hits_without_waiting(self):
        with open(self.hb, "a", encoding="utf-8") as f:
            f.write(S229_DONE + "\n")
        r = self.run_check(["--role", "Atlas", "--done", "^S2-29 (完成|阻塞)"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(S229_DONE, r.stdout)
        self.assertIn("命中 1 条", r.stdout)

    def test_6b_check_without_hit_exits_1(self):
        with open(self.hb, "a", encoding="utf-8") as f:
            f.write(S228_DONE + "\n")
        r = self.run_check(["--role", "Atlas", "--done", "^S2-29"])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("命中 0 条", r.stdout)

    def test_7_dead_pid_exits_3(self):
        dead = subprocess.Popen(["true"])
        dead.wait()
        cmd = [sys.executable, SCRIPT, "--hb", self.hb, "--poll", "1",
               "--stale", "1000", "--max", "20", "--role", "Atlas",
               "--done", "S2-29 (完成|阻塞)", "--pid", str(dead.pid)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=25)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_8_lines_before_start_do_not_count(self):
        # 文件里已有命中行，但只看启动后新追加的：新行不命中 → stale 2
        with open(self.hb, "a", encoding="utf-8") as f:
            f.write(S229_DONE + "\n")
        rc, out, _ = self.run_wait(["--role", "Atlas", "--done", "S2-29 (完成|阻塞)"],
                                   "[2026-11-30 14:30][Atlas][S2-29 进行中][进行]")
        self.assertEqual(rc, 2, out)
        self.assertIn("STALE", out)


if __name__ == "__main__":
    unittest.main()
