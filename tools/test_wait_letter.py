import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wait_letter import check, wait


class Check(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.t = 1000

    def put(self, name, ball):
        p = os.path.join(self.d.name, name)
        with open(p, "w") as f:
            f.write(f"# x\nball: {ball}\n")
        self.t += 10
        os.utime(p, (self.t, self.t))

    def test_a_new_letter_that_holds_the_ball(self):
        self.put("0140-claude-1.md", "atlas")
        self.assertEqual(check(self.d.name, "atlas", after="0139-claude-1.md"), "0140-claude-1.md")

    def test_the_letter_already_answered_is_not_new(self):
        self.put("0140-claude-1.md", "atlas")
        self.assertIsNone(check(self.d.name, "atlas", after="0140-claude-1.md"))

    def test_somebody_elses_turn(self):
        self.put("0140-claude-1.md", "atlas")
        self.put("0141-atlas-1.md", "claude")
        self.assertIsNone(check(self.d.name, "atlas", after="0140-claude-1.md"))

    def test_two_letters_may_share_a_number(self):
        self.put("0136-atlas-1.md", "user")
        self.put("0136-claude-1.md", "atlas")
        self.assertEqual(check(self.d.name, "atlas", after="0136-atlas-1.md"), "0136-claude-1.md")

    def test_the_old_name_reaches_atlas(self):
        self.put("0140-claude-1.md", "cline")
        self.assertEqual(check(self.d.name, "atlas", after=""), "0140-claude-1.md")

    def test_waiting_gives_up_on_time_and_returns_early_on_mail(self):
        slept = []
        self.assertIsNone(wait(self.d.name, "atlas", "", 30, sleep=slept.append))
        self.assertEqual(sum(slept), 30)
        self.put("0140-claude-1.md", "atlas")
        self.assertEqual(wait(self.d.name, "atlas", "", 30, sleep=lambda s: self.fail("slept")), "0140-claude-1.md")


if __name__ == "__main__":
    unittest.main()
