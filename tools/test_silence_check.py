import os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silence_check import is_executor, judge, last_letter

NOW = 1_000_000
M = 60


def state(ball, age_min, **kw):
    base = dict(letter="0125-argus-1.md", ball=ball, letter_age=age_min * M,
                claude_idle=999 * M, executor_running=False, executor_idle=999 * M)
    base.update(kw)
    return judge(base)[0]


class Judge(unittest.TestCase):
    def test_waiting_for_the_user_is_not_silence(self):
        self.assertEqual(state("user", 600), "WAIT_USER")

    def test_claude_gets_fifteen_minutes(self):
        self.assertEqual(state("claude", 14), "OK")
        self.assertEqual(state("claude", 16), "CLAUDE_SILENT")

    def test_claude_working_is_not_silent(self):
        self.assertEqual(state("claude", 60, claude_idle=2 * M), "OK")

    def test_deepseek_not_started(self):
        self.assertEqual(state("deepseek", 16), "DEEPSEEK_NOT_RUNNING")

    def test_deepseek_running_and_writing(self):
        self.assertEqual(state("deepseek", 25, executor_running=True, executor_idle=3 * M), "OK")

    def test_deepseek_running_but_hung(self):
        self.assertEqual(state("deepseek", 25, executor_running=True, executor_idle=11 * M), "DEEPSEEK_HUNG")

    def test_claude_dispatching_before_the_executor_starts(self):
        self.assertEqual(state("deepseek", 16, claude_idle=1 * M), "OK")

    def test_atlas_must_be_woken_at_once(self):
        self.assertEqual(state("atlas", 0), "ATLAS_WAKE")
        self.assertEqual(state("cline", 0), "ATLAS_WAKE")
        self.assertEqual(state("atlas", 30, executor_idle=2 * M), "OK")

    def test_argus_turn_is_immediate(self):
        self.assertEqual(state("argus", 0), "ARGUS_TURN")

    def test_a_letter_without_a_holder_is_nobodys_turn(self):
        self.assertEqual(state(None, 4), "NO_HOLDER")
        self.assertEqual(state(None, 1), "OK")
        self.assertEqual(state("nobody", 4), "NO_HOLDER")


class Executor(unittest.TestCase):
    def test_a_dispatched_run_counts(self):
        self.assertTrue(is_executor("node /opt/homebrew/bin/cline -P deepseek -m deepseek-v4-flash --yolo"))

    def test_a_window_a_person_opened_does_not(self):
        self.assertFalse(is_executor("node /opt/homebrew/bin/cline -i -P deepseek --plan"))
        self.assertFalse(is_executor(".cline --cline-hub-daemon -P deepseek"))


class Letters(unittest.TestCase):
    def test_newest_by_file_time_and_the_last_ball_line_wins(self):
        with tempfile.TemporaryDirectory() as d:
            for i, (name, body) in enumerate([
                ("0009-claude-1.md", "# a\nball: deepseek\nEOF"),
                ("0010-deepseek-2.md", "# b\n说明：ball 写 user\nball: user\n改了\nball: claude\n"),
                ("notes.md", "ball: user"),
            ]):
                p = os.path.join(d, name)
                with open(p, "w") as f:
                    f.write(body)
                os.utime(p, (NOW + i, NOW + i))
            self.assertEqual(last_letter(d)[:2], ("0010-deepseek-2.md", "claude"))

    def test_an_empty_mailbox(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(last_letter(d))


if __name__ == "__main__":
    unittest.main()
