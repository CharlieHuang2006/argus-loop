import os, sys, unittest
from urllib.parse import parse_qs, urlsplit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wake_atlas import MAX_PER_HOUR, decide, new_session, prompt_for, uri_for

NOW = 1_000_000
L = "0134-argus-1.md"


def go(**kw):
    base = dict(letter=L, ball="atlas", now=NOW, log=[], atlas_idle=3600, vscode=True, running=False)
    base.update(kw)
    return decide(**base)[0]


class Decide(unittest.TestCase):
    def test_wakes_when_it_holds_the_ball(self):
        self.assertEqual(go(), "WAKE")

    def test_the_old_name_still_counts(self):
        self.assertEqual(go(ball="cline"), "WAKE")

    def test_nobody_elses_turn(self):
        for ball in ("claude", "deepseek", "user", "argus", None):
            self.assertEqual(go(ball=ball), "NOT_ITS_TURN")

    def test_never_replaces_a_task_that_is_running(self):
        self.assertEqual(go(atlas_idle=60), "BUSY")
        # a long command writes nothing for minutes; the task is still running
        self.assertEqual(go(atlas_idle=20 * 60, running=True), "BUSY")
        self.assertEqual(go(atlas_idle=20 * 60, running=False), "WAKE")
        # a window that died mid-task must not block the mailbox for ever
        self.assertEqual(go(atlas_idle=46 * 60, running=True), "WAKE")

    def test_one_wake_per_letter(self):
        self.assertEqual(go(log=[(L, NOW - 600)]), "ALREADY_WOKEN")
        self.assertEqual(go(log=[("0133-claude-1.md", NOW - 600)]), "WAKE")

    def test_a_runaway_loop_stops(self):
        log = [(f"{i:04d}-x-1.md", NOW - 60 * i) for i in range(1, MAX_PER_HOUR + 1)]
        self.assertEqual(go(log=log), "TOO_MANY")
        self.assertEqual(go(log=[(n, t - 3600) for n, t in log]), "WAKE")

    def test_vscode_closed(self):
        self.assertEqual(go(vscode=False), "NO_VSCODE")


class Confirm(unittest.TestCase):
    def test_closing_the_old_task_is_not_an_answer(self):
        before = [("old", 100.0)]
        self.assertIsNone(new_session(before, [("old", 200.0)]))
        self.assertEqual(new_session(before, [("old", 200.0), ("new", 201.0)]), "new")


class Uri(unittest.TestCase):
    def test_round_trips_through_the_extensions_own_parsing(self):
        u = urlsplit(uri_for(prompt_for(L)))
        self.assertEqual((u.scheme, u.netloc, u.path), ("vscode", "saoudrizwan.claude-dev", "/task"))
        # the extension turns '+' into '%2B' before decoding
        self.assertEqual(parse_qs(u.query.replace("+", "%2B"))["prompt"], [prompt_for(L)])

    def test_the_prompt_carries_only_a_mailbox_file_name(self):
        self.assertIn(L, prompt_for(L))
        self.assertIn("wait_letter.py atlas", prompt_for(L))
        for bad in ("../x.md", "0134-a b-1.md", "x; rm.md", "0134-argus-1.md\nhi"):
            with self.assertRaises(ValueError):
                prompt_for(bad)


if __name__ == "__main__":
    unittest.main()
